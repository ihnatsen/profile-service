from pydantic import EmailStr, field_validator
from app.auth.schemas.base import CamelModel
from app.profile.helpers.contact_info_validators import validate_email


class ResendTemporaryPasswordRequest(CamelModel):
    email: EmailStr

    @field_validator("email")
    def validate_email_format(cls, value: str) -> str:
        return validate_email(value)
