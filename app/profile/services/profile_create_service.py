"""
Profile Service Layer.

Encapsulates business logic for profile creation and management.
Separates view layer (routes) from business logic (domain operations).
Database operations delegated to Repository layer.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.core.config import settings
from app.profile.models import ProfileType
from app.core.enums.profile_enums import ConsentType
from app.profile.schemas.profile_agreement import (
    CreateProfileRequest,
    CreateProfileResponse,
)
from app.api.services.user_address_service import (
    validate_and_save_address,
)
from app.api.schemas.user_address_schema import (
    Address as APIAddress,
    AddressInfo as APIAddressInfo,
)
from app.auth.schemas.base import UserProfileInfo
from app.profile.services.user_repository_service import user_repository
from app.core.utils.user_utils import hash_password
from app.core.utils.db_validators import passport_exists, phone_exists
from app.api.services.auth_service import AuthService


class ProfileService:
    """Service for handling profile business logic."""

    def _prepare_consents(
        self, profile_data: CreateProfileRequest
    ) -> list[tuple["ConsentType", datetime, str | None]]:
        """Normalize consents from the request into
        (ConsentType, created_at, consent_version).

        Converts incoming agreement.type into the ConsentType enum. If a
        value is invalid an HTTP 422 is raised.
        """
        from app.core.enums.profile_enums import ConsentType
        import re

        def to_consent_type(val) -> "ConsentType":
            if isinstance(val, ConsentType):
                return val
            if isinstance(val, str):
                s = val.strip()
                if not s:
                    raise ValueError("empty consent type")
                # Try direct value match (enum value)
                try:
                    return ConsentType(s)
                except Exception:
                    pass
                # Try name lookup (case-insensitive)
                try:
                    return ConsentType[s.upper()]
                except Exception:
                    pass
                # Normalize separators to underscore and try again
                key = re.sub(r"[^0-9A-Za-z]+", "_", s).upper()
                try:
                    return ConsentType[key]
                except Exception:
                    pass
            raise ValueError(f"Invalid consent type: {val}")

        consents: list[tuple["ConsentType", datetime, str | None]] = []
        for agreement in getattr(profile_data, "agreements", []) or []:
            at = getattr(agreement, "type", None)
            raw = at
            # Normalize the incoming token for flexible matching of combined
            # forms like "PRIVACY_POLICY_AND_TERMS_OF_USE" or variants.
            norm = re.sub(r"[^0-9A-Za-z]+", "_", str(raw or "")).upper()

            # Detect combined form (privacy + terms) and add two consent
            # records rather than trying to map it to a single enum value.
            if (
                "PRIVACY_POLICY" in norm
                and ("TERM" in norm or "TERMS" in norm)
            ):
                created_at = datetime.utcnow()
                version = getattr(agreement, "version", None)
                consents.append((ConsentType.PRIVACY_POLICY, created_at, version))
                consents.append((ConsentType.TERMS_AND_CONDITIONS, created_at, version))
                continue

            try:
                ct = to_consent_type(at)
            except Exception:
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
            # `consent_version` is optional and can be attached later when the
            # API provides a source/version field.
            consents.append((ct, datetime.utcnow(), getattr(agreement, "version", None)))

        # Ensure required consents are present. For temporary profile
        # creation the banking agreement must be accepted by the user.
        # Assumption: BANKING_AGREEMENT is required for this flow. If you
        # want to require additional agreements, update the `required`
        # set accordingly.
        required = {ConsentType.BANKING_AGREEMENT}
        present = {c for c, _, __ in consents}

        # If PRIVACY_POLICY is present but TERMS_AND_CONDITIONS isn't, add
        # a TERMS_AND_CONDITIONS entry for each PRIVACY_POLICY consent so
        # the DB contains both records (privacy + terms).
        if ConsentType.PRIVACY_POLICY in present and (
            ConsentType.TERMS_AND_CONDITIONS not in present
        ):
            terms_to_add = []
            for (c, created_at, version) in consents:
                if c == ConsentType.PRIVACY_POLICY:
                    terms_to_add.append(
                        (ConsentType.TERMS_AND_CONDITIONS, created_at, version)
                    )
            if terms_to_add:
                consents.extend(terms_to_add)
                present = {c for c, _, __ in consents}
        missing = required - present
        if missing:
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
                                "message": (
                                    f"Missing required agreements: {missing_names}"
                                ),
                            }
                        ]
                    },
                },
            )

        return consents

    async def _prepare_addresses(
        self, profile_data: CreateProfileRequest
    ) -> list[dict]:
        """Prepare address dicts for DB persistence and run postal->city checks."""
        addresses_for_db: list[dict] = []

        from app.core.enums.profile_enums import AddressType

        # Build API AddressInfo for centralized validation
        api_registration = None
        api_billing = None
        # Read optional flag from request (defaults False)
        billing_same_as_registration = getattr(profile_data, "billing_same_as_registration", False)

        for addr in getattr(profile_data, "addresses", []) or []:
            atype = getattr(addr, "type", None)
            if atype is None:
                continue
            t = str(atype).lower()
            # Only allow explicit address types. The API contract accepts
            # just 'registration' and 'billing' — any other value is a
            # client error and should be rejected with a structured
            # validation response.
            if t == "registration":
                api_registration = APIAddress(
                    street=str(addr.street or ""),
                    houseNumber=str(getattr(addr, "house_number", "")),
                    apartment=str(getattr(addr, "apartment", "") or ""),
                    country=str(getattr(addr, "country", "Poland") or "Poland"),
                    postalCode=str(getattr(addr, "postal_code", "") or ""),
                    city=str(getattr(addr, "city", "") or ""),
                )
                addresses_for_db.append({
                    "address_type": AddressType.REGISTRATION,
                    "street": addr.street,
                    "house_number": getattr(addr, "house_number", None),
                    "apartment": getattr(addr, "apartment", None),
                    "country": getattr(addr, "country", None),
                    "postal_code": getattr(addr, "postal_code", None),
                    "city": getattr(addr, "city", None),
                })
            elif t == "billing":
                api_billing = APIAddress(
                    street=str(addr.street or ""),
                    houseNumber=str(getattr(addr, "house_number", "")),
                    apartment=str(getattr(addr, "apartment", "") or ""),
                    country=str(getattr(addr, "country", "Poland") or "Poland"),
                    postalCode=str(getattr(addr, "postal_code", "") or ""),
                    city=str(getattr(addr, "city", "") or ""),
                )
                addresses_for_db.append({
                    "address_type": AddressType.BILLING,
                    "street": addr.street,
                    "house_number": getattr(addr, "house_number", None),
                    "apartment": getattr(addr, "apartment", None),
                    "country": getattr(addr, "country", None),
                    "postal_code": getattr(addr, "postal_code", None),
                    "city": getattr(addr, "city", None),
                })
            else:
                # Unknown address type -> validation error
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "code": "VALIDATION_ERROR",
                        "message": "Validation Error",
                        "details": {
                            "addresses": [
                                {
                                    "key": "validation.body.invalid",
                                    "message": (
                                        f"Invalid address type: {atype}"
                                    ),
                                }
                            ]
                        },
                    },
                )

        # If we have at least registration (required by API AddressInfo)
        if api_registration is not None:
            # Pass the explicit flag from the request into the AddressInfo
            # so the lower-level address validator can behave accordingly.
            api_info = APIAddressInfo(
                registrationAddress=api_registration,
                billingAddress=api_billing,
                billingSameAsRegistration=bool(billing_same_as_registration),
            )
            # This will raise HTTPException if validation fails
            await validate_and_save_address(api_info)

            # If client asked to copy registration -> billing, append a
            # billing copy to the list we will persist (only if a billing
            # row isn't already present).
            if billing_same_as_registration and api_billing is None:
                reg = next((a for a in addresses_for_db if a.get("address_type") == AddressType.REGISTRATION), None)
                if reg is not None and not any(a.get("address_type") == AddressType.BILLING for a in addresses_for_db):
                    bill_copy = {**reg, "address_type": AddressType.BILLING}
                    addresses_for_db.append(bill_copy)

        return addresses_for_db

    async def create_temporary_profile(
        self,
        profile_data: CreateProfileRequest,
        db: AsyncSession,
    ) -> CreateProfileResponse:
        """
        Create temporary user profile with 24-hour password.

        Implements US 1.1.5 Scenario 2: Visitor accepts banking agreement.

        Args:
            profile_data: Profile creation request data
            db: Database session

        Returns:
            CreateProfileResponse with user_id, email, message,
            expires_at
        """
        # Contact info is nested under `contact`
        # Constants for repeated validation keys
        VALIDATION_BODY_DUPLICATE = "validation.body.duplicate"

        contact = getattr(profile_data, "contact", None)
        contact_email = getattr(contact, "email", None) if contact else None
        contact_phone = getattr(contact, "phone", None) if contact else None

        # Narrow contact values to strings for validators/repository
        contact_email_str: str = contact_email or ""
        contact_phone_str: str = contact_phone or ""

        # Check existing user (through Repository)
        existing = await user_repository.find_by_email(db, contact_email_str)
        if existing:
            # Return structured validation error with 409 Conflict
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

        # Prepare consents and addresses
        consents = self._prepare_consents(profile_data)
        addresses_for_db = await self._prepare_addresses(profile_data)

        # Create user via repository
        # Extract personal info from the validated request model
        pi = getattr(profile_data, "personal_info", None)

        # NOTE: Request-level validation (Pydantic) performs field validation
        # for personal info, contact and address shapes. We rely on the
        # request model to raise 422 for malformed input and keep only
        # persistence/uniqueness checks here (passport/email/phone).

        # Check passport uniqueness (if provided)
        # Move uniqueness checks into a small helper to keep the
        # cognitive complexity of the parent function low.
        async def _check_uniqueness():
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
                                        "key": VALIDATION_BODY_DUPLICATE,
                                        "message": (
                                            "User account with this passport ID "
                                            "already exists."
                                        ),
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
                                    "key": VALIDATION_BODY_DUPLICATE,
                                    "message": (
                                        "User profile with this phone number "
                                        "already exists."
                                    ),
                                }
                            ]
                        },
                    },
                )

        await _check_uniqueness()

        # Only create the Cognito user after all local validation and
        # uniqueness checks succeed, so failed sign-up attempts do not leave
        # external side effects behind.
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
        expires_at = (
            datetime.now(timezone.utc)
            + timedelta(hours=settings.TEMP_PASSWORD_EXPIRE_HOURS)
        )

        try:
            result_user = await user_repository.create_user_with_credentials(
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
            await AuthService.admin_delete_user(contact_email_str, cognito_sub)
            raise

        # Send temporary password email. If the email sending fails we
        # propagate a 500 error to the client to indicate the operation
        # didn't fully complete (user was created in Cognito and DB but
        # notification failed).
        try:
            await AuthService.send_temporary_password_email(
                contact_email_str, temp_pass
            )
        except Exception as e:
            # Log and raise a 500 so caller knows notification failed.
            from app.logger import logger

            logger.exception(
                f"Failed to send temporary password email: {e}"
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(e),
            )

        # Return minimal response (user id)
        return CreateProfileResponse(userId=str(result_user.id))

    async def get_user_by_email(
        self, email: str, db: Optional[AsyncSession] = None
    ) -> Optional[UserProfileInfo]:
        """
        Fetch user profile by email.

        Returns UserProfileInfo schema or None if not found.
        """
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
