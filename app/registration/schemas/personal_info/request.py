from pydantic import field_validator
from typing import Optional
from app.registration.helpers.personal_info_validators import (
    validate_birth_date,
    validate_name,
    validate_passport,
)
from app.registration.schemas.personal_info.base import PersonalInfoBase

class PersonalInfoRequest(PersonalInfoBase):
    """Payload for US-1.1.1 Input personal data."""

    @field_validator("first_name")
    def validate_first_name(cls, v: str) -> str:
        return validate_name(v, "First name")

    @field_validator("last_name")
    def validate_last_name(cls, v: str) -> str:
        return validate_name(v, "Last name")

    @field_validator("middle_name")
    def validate_middle_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return v
        return validate_name(v, "Middle name")

    @field_validator("passport_id")
    def validate_passport_id(cls, v: str) -> str:
        return validate_passport(v)

    @field_validator("birth_date")
    def validate_birth(cls, v: str) -> str:
        return validate_birth_date(v)
