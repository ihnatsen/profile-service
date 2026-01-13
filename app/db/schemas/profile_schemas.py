"""
Profile Pydantic Schemas (US-1.1.1 - Personal Info).

Contains schemas for personal information management.
For US-1.1.5 profile schemas, see app.db.schemas.profile package.
"""

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, field_validator

from app.api.services.validators import (
    validate_birth_date,
    validate_name,
    validate_passport,
)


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
