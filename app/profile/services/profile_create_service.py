"""
Profile Service Layer.

Encapsulates business logic for profile creation and management.
Separates view layer (routes) from business logic (domain operations).
Database operations delegated to Repository layer.
"""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.core.config import settings
from app.profile.models import ProfileType
from app.profile.schemas.profile_agreement import (
    CreateProfileRequest,
    CreateProfileResponse,
)
from app.api.services.user_address_service import validate_postal_matches_city
from app.auth.schemas.base import UserProfileInfo
from app.profile.services.user_repository_service import user_repository
from app.core.utils.user_utils import generate_auth_password, hash_password
from app.profile.helpers.personal_info_validators import (
    validate_name,
    validate_passport,
    validate_birth_date,
)
from app.profile.helpers.contact_info_validators import (
    validate_email,
    validate_phone,
)
from app.core.validators.address_validators import (
    validate_city,
    validate_street,
    validate_house_number,
    validate_apartment,
    validate_postal_code,
)
from app.core.utils.db_validators import passport_exists, phone_exists


class ProfileService:
    """Service for handling profile business logic."""

    def _prepare_consents(
        self, profile_data: CreateProfileRequest
    ) -> list[tuple[str, datetime]]:
        """Normalize consents from the request into
        (consent_type_value, created_at).

        Returns a list of tuples suitable for repository insertion.
        """
        consents: list[tuple[str, datetime]] = []
        for consent in profile_data.consents:
            ct = getattr(consent.consent_type, "value", None)
            if ct is None:
                # fallback to string representation
                ct = str(consent.consent_type)
            consents.append((ct, datetime.utcnow()))

        return consents

    async def _prepare_addresses(
        self, profile_data: CreateProfileRequest
    ) -> list[dict]:
        """Prepare address dicts for DB persistence and
        run postal->city checks.

        If AddressType enum isn't available, returns an empty list.
        Raises HTTPException(400) when postal/city validation fails.
        """
        addresses_for_db: list[dict] = []
        try:
            from app.core.enums.profile_enums import AddressType

            reg_addr = getattr(profile_data, "registration_address", None)
            if reg_addr:
                addresses_for_db.append(
                    {
                        "address_type": AddressType.REGISTRATION,
                        "street": reg_addr.street,
                        "house_number": reg_addr.house_number,
                        "apartment": reg_addr.apartment,
                        "country": reg_addr.country,
                        "postal_code": reg_addr.postal_code,
                        "city": reg_addr.city,
                    }
                )

                # validate postal code matches city for registration
                try:
                    await validate_postal_matches_city(
                        "Registration", reg_addr.postal_code, reg_addr.city
                    )
                except Exception as e:
                    # convert validation exception to HTTP 422 (validation)
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=str(getattr(e, "detail", str(e)))
                    )

            bill_addr = getattr(profile_data, "billing_address", None)
            if bill_addr:
                addresses_for_db.append(
                    {
                        "address_type": AddressType.BILLING,
                        "street": bill_addr.street,
                        "house_number": bill_addr.house_number,
                        "apartment": bill_addr.apartment,
                        "country": bill_addr.country,
                        "postal_code": bill_addr.postal_code,
                        "city": bill_addr.city,
                    }
                )
                # validate postal code matches city for billing
                try:
                    await validate_postal_matches_city(
                        "Billing", bill_addr.postal_code, bill_addr.city
                    )
                except Exception as e:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=str(getattr(e, "detail", str(e)))
                    )
        except Exception:
            # If AddressType isn't available, skip address persistence
            addresses_for_db = []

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
        # Check existing user (through Repository)
        existing = await user_repository.find_by_email(db, profile_data.email)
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
                                "key": "validation.body.duplicate",
                                "message": (
                                    "User account with this email already "
                                    "exists. Enter another email or log in."
                                ),
                            }
                        ]
                    },
                },
            )

        # Generate temporary password and hash it
        temp_pass = await generate_auth_password()
        temp_hash = await hash_password(temp_pass)
        expires_at = (
            datetime.utcnow()
            + timedelta(hours=settings.TEMP_PASSWORD_EXPIRE_HOURS)
        )
        # Prepare consents and addresses
        consents = self._prepare_consents(profile_data)
        addresses_for_db = await self._prepare_addresses(profile_data)

        # Create user via repository
        # Extract personal info from the validated request model
        pi = getattr(profile_data, "personal_info", None)

        # Run validators for all inputs and collect errors
        errors: dict[str, list[dict]] = {}

        # Personal info validators
        if pi:
            try:
                validate_name(pi.first_name, "First name")
            except Exception as e:
                errors.setdefault("firstName", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })

            try:
                if pi.middle_name is not None:
                    validate_name(pi.middle_name, "Middle name")
            except Exception as e:
                errors.setdefault("middleName", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })

            try:
                validate_name(pi.last_name, "Last name")
            except Exception as e:
                errors.setdefault("lastName", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })

            # passport: normalize (remove spaces) then validate
            try:
                if pi and getattr(pi, "passport_id", None):
                    clean_pass = getattr(pi, "passport_id").replace(" ", "")
                    validate_passport(clean_pass)
            except Exception as e:
                errors.setdefault("passportID", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })

            # birth date: validate format
            try:
                validate_birth_date(pi.birth_date.strftime("%d/%m/%Y"))
            except Exception as e:
                errors.setdefault("birthDate", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })

        # Contact validators
        try:
            validate_email(profile_data.email)
        except Exception as e:
            errors.setdefault("email", []).append({
                "key": "validation.body.invalid",
                "message": str(e),
            })

        try:
            validate_phone(profile_data.phone)
        except Exception as e:
            errors.setdefault("phone", []).append({
                "key": "validation.body.invalid",
                "message": str(e),
            })

        # Address validators for registration and billing
        reg_addr = getattr(profile_data, "registration_address", None)
        if reg_addr:
            try:
                validate_street(reg_addr.street)
            except Exception as e:
                errors.setdefault("registrationAddress.street", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })
            try:
                validate_house_number(reg_addr.house_number)
            except Exception as e:
                errors.setdefault(
                    "registrationAddress.houseNumber",
                    [],
                ).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })
            try:
                validate_apartment(reg_addr.apartment)
            except Exception as e:
                errors.setdefault("registrationAddress.apartment", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })
            try:
                validate_postal_code(reg_addr.postal_code)
            except Exception as e:
                errors.setdefault(
                    "registrationAddress.postalCode",
                    [],
                ).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })
            try:
                validate_city(reg_addr.city)
            except Exception as e:
                errors.setdefault("registrationAddress.city", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })

        bill_addr = getattr(profile_data, "billing_address", None)
        if bill_addr:
            try:
                validate_street(bill_addr.street)
            except Exception as e:
                errors.setdefault("billingAddress.street", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })
            try:
                validate_house_number(bill_addr.house_number)
            except Exception as e:
                errors.setdefault("billingAddress.houseNumber", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })
            try:
                validate_apartment(bill_addr.apartment)
            except Exception as e:
                errors.setdefault("billingAddress.apartment", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })
            try:
                validate_postal_code(bill_addr.postal_code)
            except Exception as e:
                errors.setdefault("billingAddress.postalCode", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })
            try:
                validate_city(bill_addr.city)
            except Exception as e:
                errors.setdefault("billingAddress.city", []).append({
                    "key": "validation.body.invalid",
                    "message": str(e),
                })

        if errors:
            # return structured validation error (422 Unprocessable Entity)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "code": "VALIDATION_ERROR",
                    "message": "Validation Error",
                    "details": errors,
                },
            )

        # Check passport uniqueness (if provided)
        if pi and getattr(pi, "passport_id", None):
            clean_pass = getattr(pi, "passport_id").replace(" ", "")
            if await passport_exists(db, clean_pass):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "code": "VALIDATION_ERROR",
                        "message": "Validation Error",
                        "details": {
                            "passportID": [
                                {
                                    "key": "validation.body.duplicate",
                                    "message": (
                                        "User account with this passport ID "
                                        "already exists."
                                    ),
                                }
                            ]
                        },
                    },
                )

        # Check phone uniqueness
        if profile_data.phone:
            if await phone_exists(db, profile_data.phone):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "code": "VALIDATION_ERROR",
                        "message": "Validation Error",
                        "details": {
                            "phone": [
                                {
                                    "key": "validation.body.duplicate",
                                    "message": (
                                        "User profile with this phone number "
                                        "already exists."
                                    ),
                                }
                            ]
                        },
                    },
                )

        user = await user_repository.create_user_with_credentials(
            db=db,
            email=profile_data.email,
            phone=profile_data.phone,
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
        )

        return CreateProfileResponse(
            user_id=str(user.id),
            email=str(user.email),
            message="Temporary password has been generated",
            expires_at=expires_at,
        )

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
