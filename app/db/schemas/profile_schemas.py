"""
Profile Pydantic Schemas.

Contains all Pydantic models for profile-related API requests and responses.
"""

from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.api.routers.enums import ConsentTypeEnum
from app.api.services.validators import validate_passport, validate_name, validate_birth_date


# Consent-related schemas (US-1.1.5)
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


# Personal info schemas (US-1.1.1)
class PersonalInfoBase(BaseModel):
    first_name: str = Field(..., min_length=2, max_length=30)
    last_name: str = Field(..., min_length=2, max_length=30)
    middle_name: Optional[str] = Field(None, max_length=30)
    passport_id: str = Field(..., min_length=7, max_length=20)
    birth_date: str

    @field_validator("first_name")
    def validate_first_name(cls, v: str) -> str:
        return validate_name(v, "First name")

    @field_validator("last_name")
    def validate_last_name(cls, v: str) -> str:
        return validate_name(v, "Last name")

    @field_validator("middle_name")
    def validate_middle_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        return validate_name(v, "Middle name")

    @field_validator("passport_id")
    def validate_passport_id(cls, v: str) -> str:
        return validate_passport(v)

    @field_validator("birth_date")
    def validate_birth(cls, v: str) -> date:
        return validate_birth_date(v)


class PersonalCreate(PersonalInfoBase):
    """Payload for US-1.1.1 Input personal data."""


class PersonalRead(PersonalInfoBase):

    class Config:
        orm_mode = True
