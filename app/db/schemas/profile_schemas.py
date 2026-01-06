"""
Profile Pydantic Schemas.

Contains all Pydantic models for profile-related API requests and responses.
"""

from datetime import datetime
from pydantic import BaseModel, EmailStr, field_validator

from app.api.routers.enums import ConsentTypeEnum


class ConsentRequest(BaseModel):
    """User consent for a specific agreement."""

    consent_type: ConsentTypeEnum

    class Config:
        use_enum_values = True


class CreateProfileRequest(BaseModel):
    """Request to create temporary user profile."""

    email: EmailStr
    phone: str
    consents: list[ConsentRequest]

    @field_validator("consents")
    @classmethod
    def validate_all_consents_present(
        cls, v: list[ConsentRequest]
    ) -> list[ConsentRequest]:
        """Validate that all 3 required consent types are provided."""
        required = {
            ConsentTypeEnum.BANKING_AGREEMENT,
            ConsentTypeEnum.PRIVACY_POLICY,
            ConsentTypeEnum.TERMS_AND_CONDITIONS,
        }
        provided = {c.consent_type for c in v}
        missing = required - provided

        if missing:
            missing_names = ", ".join(c.value for c in missing)
            raise ValueError(f"Missing required consents: {missing_names}")

        return v


class CreateProfileResponse(BaseModel):
    """Response after successful profile creation."""

    user_id: int
    email: str
    temporary_password: str
    expires_at: datetime
