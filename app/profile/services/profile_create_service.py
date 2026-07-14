"""
Profile Service Layer.

Encapsulates business logic for profile creation and management.
Separates view layer (routes) from business logic (domain operations).
Database operations delegated to Repository layer.
"""

import re
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.api.schemas.user_address_schema import Address as APIAddress
from app.api.schemas.user_address_schema import AddressInfo as APIAddressInfo
from app.api.services.auth_service import AuthService
from app.api.services.user_address_service import validate_and_save_address
from app.auth.schemas.base import UserProfileInfo
from app.core.config import settings
from app.core.enums.profile_enums import ConsentType
from app.core.utils.db_validators import passport_exists, phone_exists
from app.core.utils.redirect_utils import resolve_redirect_target
from app.core.utils.user_utils import hash_password
from app.profile.models import ProfileType
from app.profile.schemas.profile_agreement import (
    CreateProfileRequest,
    CreateProfileResponse,
)
from app.profile.services.user_repository_service import user_repository


def _consent_type_by_value(s: str) -> "ConsentType | None":
    try:
        return ConsentType(s)
    except Exception:
        return None


def _consent_type_by_name(s: str) -> "ConsentType | None":
    try:
        return ConsentType[s.upper()]
    except Exception:
        return None


def _consent_type_by_key(s: str) -> "ConsentType":
    key = re.sub(r"[^0-9A-Za-z]+", "_", s).upper()
    return ConsentType[key]


def _to_consent_type_from_str(s: str) -> "ConsentType":
    s = s.strip()
    if not s:
        raise ValueError("empty consent type")
    return (
        _consent_type_by_value(s) or _consent_type_by_name(s) or _consent_type_by_key(s)
    )


def _to_consent_type(val) -> "ConsentType":
    if isinstance(val, ConsentType):
        return val
    if isinstance(val, str):
        return _to_consent_type_from_str(val)
    raise ValueError(f"Invalid consent type: {val}")


def _is_combined_privacy_terms(norm: str) -> bool:
    return "PRIVACY_POLICY" in norm and ("TERM" in norm or "TERMS" in norm)


def _ensure_terms_paired_with_privacy(consents: list, present: set) -> tuple[list, set]:
    if ConsentType.PRIVACY_POLICY not in present:
        return consents, present
    if ConsentType.TERMS_AND_CONDITIONS in present:
        return consents, present
    terms_to_add = [
        (ConsentType.TERMS_AND_CONDITIONS, created_at, version)
        for (c, created_at, version) in consents
        if c == ConsentType.PRIVACY_POLICY
    ]
    if terms_to_add:
        consents.extend(terms_to_add)
        present = {c for c, _, __ in consents}
    return consents, present


def _build_address_db_dict(addr, address_type) -> dict:
    return {
        "address_type": address_type,
        "street": addr.street,
        "house_number": getattr(addr, "house_number", None),
        "apartment": getattr(addr, "apartment", None),
        "country": getattr(addr, "country", None),
        "postal_code": getattr(addr, "postal_code", None),
        "city": getattr(addr, "city", None),
    }


def _build_api_address(addr) -> APIAddress:
    return APIAddress(
        street=str(addr.street or ""),
        houseNumber=str(getattr(addr, "house_number", "")),
        apartment=str(getattr(addr, "apartment", "") or ""),
        country=str(getattr(addr, "country", "Poland") or "Poland"),
        postalCode=str(getattr(addr, "postal_code", "") or ""),
        city=str(getattr(addr, "city", "") or ""),
    )


def _raise_invalid_consent(at) -> None:
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail={
            "code": "VALIDATION_ERROR",
            "message": "Validation Error",
            "details": {
                "agreements": [
                    {
                        "key": "validation.body.invalid",
                        "message": f"Invalid consent type: {at}",
                    }
                ]
            },
        },
    )


def _raise_missing_consents(missing: set) -> None:
    missing_names = ", ".join(sorted([m.value for m in missing]))
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail={
            "code": "VALIDATION_ERROR",
            "message": "Validation Error",
            "details": {
                "agreements": [
                    {
                        "key": "validation.agreements.missing",
                        "message": f"Missing required agreements: {missing_names}",
                    }
                ]
            },
        },
    )


def _raise_invalid_address_type(atype) -> None:
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail={
            "code": "VALIDATION_ERROR",
            "message": "Validation Error",
            "details": {
                "addresses": [
                    {
                        "key": "validation.body.invalid",
                        "message": f"Invalid address type: {atype}",
                    }
                ]
            },
        },
    )


def _process_billing_same_as_registration(
    addresses_for_db: list, billing_same_as_registration: bool, api_billing
) -> list:
    from app.core.enums.profile_enums import AddressType

    if not (billing_same_as_registration and api_billing is None):
        return addresses_for_db
    reg = next(
        (
            a
            for a in addresses_for_db
            if a.get("address_type") == AddressType.REGISTRATION
        ),
        None,
    )
    if reg is not None and not any(
        a.get("address_type") == AddressType.BILLING for a in addresses_for_db
    ):
        addresses_for_db.append({**reg, "address_type": AddressType.BILLING})
    return addresses_for_db


class ProfileService:
    """Service for handling profile business logic."""

    def _process_agreement(self, agreement, consents: list) -> list:
        at = getattr(agreement, "type", None)
        norm = re.sub(r"[^0-9A-Za-z]+", "_", str(at or "")).upper()
        version = getattr(agreement, "version", None)

        if _is_combined_privacy_terms(norm):
            created_at = datetime.utcnow()
            consents.append((ConsentType.PRIVACY_POLICY, created_at, version))
            consents.append((ConsentType.TERMS_AND_CONDITIONS, created_at, version))
            return consents

        try:
            ct = _to_consent_type(at)
        except Exception:
            _raise_invalid_consent(at)
        consents.append((ct, datetime.utcnow(), version))
        return consents

    def _prepare_consents(
        self, profile_data: CreateProfileRequest
    ) -> list[tuple["ConsentType", datetime, str | None]]:
        consents: list[tuple["ConsentType", datetime, str | None]] = []

        for agreement in getattr(profile_data, "agreements", []) or []:
            consents = self._process_agreement(agreement, consents)

        required = {ConsentType.BANKING_AGREEMENT}
        present = {c for c, _, __ in consents}
        consents, present = _ensure_terms_paired_with_privacy(consents, present)

        missing = required - present
        if missing:
            _raise_missing_consents(missing)

        return consents

    def _process_address(
        self, addr, addresses_for_db: list, api_registration, api_billing
    ):
        from app.core.enums.profile_enums import AddressType

        atype = getattr(addr, "type", None)
        if atype is None:
            return addresses_for_db, api_registration, api_billing
        t = str(atype).lower()
        if t == "registration":
            api_registration = _build_api_address(addr)
            addresses_for_db.append(
                _build_address_db_dict(addr, AddressType.REGISTRATION)
            )
        elif t == "billing":
            api_billing = _build_api_address(addr)
            addresses_for_db.append(_build_address_db_dict(addr, AddressType.BILLING))
        else:
            _raise_invalid_address_type(atype)
        return addresses_for_db, api_registration, api_billing

    async def _prepare_addresses(
        self, profile_data: CreateProfileRequest
    ) -> list[dict]:
        addresses_for_db: list[dict] = []
        api_registration = None
        api_billing = None
        billing_same_as_registration = getattr(
            profile_data, "billing_same_as_registration", False
        )

        for addr in getattr(profile_data, "addresses", []) or []:
            addresses_for_db, api_registration, api_billing = self._process_address(
                addr, addresses_for_db, api_registration, api_billing
            )

        if api_registration is not None:
            api_info = APIAddressInfo(
                registrationAddress=api_registration,
                billingAddress=api_billing,
                billingSameAsRegistration=bool(billing_same_as_registration),
            )
            await validate_and_save_address(api_info)
            addresses_for_db = _process_billing_same_as_registration(
                addresses_for_db, billing_same_as_registration, api_billing
            )

        return addresses_for_db

    async def _check_uniqueness(self, db, pi, contact_phone, validation_key) -> None:
        if pi and getattr(pi, "passport_id", None):
            clean_pass = getattr(pi, "passport_id").replace(" ", "")
            if await passport_exists(db, clean_pass):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "code": "VALIDATION_ERROR",
                        "message": "Validation Error",
                        "details": {
                            "passportId": [
                                {
                                    "key": validation_key,
                                    "message": "User account with this passport ID already exists.",
                                }
                            ]
                        },
                    },
                )

        if contact_phone and await phone_exists(db, contact_phone):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "VALIDATION_ERROR",
                    "message": "Validation Error",
                    "details": {
                        "phone": [
                            {
                                "key": validation_key,
                                "message": "User profile with this phone number already exists.",
                            }
                        ]
                    },
                },
            )

    async def _create_db_user(
        self,
        db,
        contact_email_str,
        contact_phone_str,
        temp_hash,
        expires_at,
        consents,
        addresses_for_db,
        pi,
        cognito_sub,
        contact_email_orig,
    ):
        try:
            return await user_repository.create_user_with_credentials(
                db=db,
                email=contact_email_str,
                phone=contact_phone_str,
                profile_type=ProfileType.TEMPORARY,
                temp_password_hash=temp_hash,
                temp_expires_at=expires_at,
                consents=consents,
                addresses=addresses_for_db,
                first_name=getattr(pi, "first_name", None) if pi else None,
                last_name=getattr(pi, "last_name", None) if pi else None,
                middle_name=getattr(pi, "middle_name", None) if pi else None,
                passport_id=getattr(pi, "passport_id", None) if pi else None,
                birth_date=getattr(pi, "birth_date", None) if pi else None,
                cognito_sub=cognito_sub,
            )
        except HTTPException:
            raise
        except Exception:
            await AuthService.admin_delete_user(contact_email_orig, cognito_sub)
            raise

    async def create_temporary_profile(
        self,
        profile_data: CreateProfileRequest,
        db: AsyncSession,
    ) -> CreateProfileResponse:
        """Create temporary user profile with 24-hour password."""
        VALIDATION_BODY_DUPLICATE = "validation.body.duplicate"

        contact = getattr(profile_data, "contact", None)
        contact_email = getattr(contact, "email", None) if contact else None
        contact_phone = getattr(contact, "phone", None) if contact else None
        contact_email_str: str = contact_email or ""
        contact_phone_str: str = contact_phone or ""

        existing = await user_repository.find_by_email(db, contact_email_str)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "VALIDATION_ERROR",
                    "message": "Validation Error",
                    "details": {
                        "email": [
                            {
                                "key": VALIDATION_BODY_DUPLICATE,
                                "message": (
                                    "User account with this email already "
                                    "exists. Enter another email or log in."
                                ),
                            }
                        ]
                    },
                },
            )

        consents = self._prepare_consents(profile_data)
        addresses_for_db = await self._prepare_addresses(profile_data)
        pi = getattr(profile_data, "personal_info", None)

        await self._check_uniqueness(db, pi, contact_phone, VALIDATION_BODY_DUPLICATE)

        cognito_user = await AuthService.create_user_with_temporary_password(
            contact_email_str,
            allow_orphan_recovery=True,
        )
        temp_pass = cognito_user.temporary_password
        cognito_sub = cognito_user.cognito_sub

        sub_owner = await user_repository.find_by_cognito_sub(db, cognito_sub)
        if sub_owner is not None:
            await AuthService.admin_delete_user(contact_email_str, cognito_sub)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "VALIDATION_ERROR",
                    "message": "Validation Error",
                    "details": {
                        "cognitoSub": [
                            {
                                "key": VALIDATION_BODY_DUPLICATE,
                                "message": (
                                    "An account is already linked to this "
                                    "identity. Contact support if you need help."
                                ),
                            }
                        ]
                    },
                },
            )

        temp_hash = await hash_password(temp_pass)
        expires_at = datetime.now(timezone.utc) + timedelta(
            hours=settings.TEMP_PASSWORD_EXPIRE_HOURS
        )

        result_user = await self._create_db_user(
            db,
            contact_email_str,
            contact_phone_str,
            temp_hash,
            expires_at,
            consents,
            addresses_for_db,
            pi,
            cognito_sub,
            contact_email_str,
        )

        try:
            await AuthService.send_temporary_password_email(
                contact_email_str, temp_pass
            )
        except Exception as e:
            from app.logger import logger

            logger.exception(f"Failed to send temporary password email: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(e),
            )

        return CreateProfileResponse(
            userId=str(result_user.id),
            redirectTarget=resolve_redirect_target(profile_data.redirect_target),
        )

    async def get_user_by_email(
        self, email: str, db: Optional[AsyncSession] = None
    ) -> Optional[UserProfileInfo]:
        """Fetch user profile by email."""
        assert db is not None, "Database session is required"

        user = await user_repository.find_by_email(db, email)
        if not user:
            return None

        return UserProfileInfo(
            email=str(user.email),
            type=getattr(user.profile_type, "value", "unknown"),
            is_blocked=getattr(user, "is_blocked", False),
        )


# Singleton instance
profile_service = ProfileService()
