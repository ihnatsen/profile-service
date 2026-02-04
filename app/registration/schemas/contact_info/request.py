from pydantic import field_validator
from typing import Any

from app.registration.schemas.contact_info.base import ContactInfoBase
from app.registration.helpers.contact_info_validators import validate_email
from app.registration.helpers.contact_info_validators import validate_phone
class ContactInfoRequest(ContactInfoBase):

    @field_validator("email")
    def validate_email(self, v: str) -> str:
        return validate_email(v)

    @field_validator("phone")
    def validate_phone(self, v: str) -> str:
        return validate_phone(v)