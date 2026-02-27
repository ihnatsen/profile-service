from pydantic import EmailStr, field_validator

from app.auth.schemas.base import CamelModel
from app.profile.helpers.contact_info_validators import validate_email


class SendTemporaryPasswordRequest(CamelModel):
    email: EmailStr

    @field_validator("email")
    def validate_email(cls, v) -> str:
        return validate_email(v)


class InitiateAuthRequest(CamelModel):
    email: EmailStr
    temporary_password: str

    @field_validator("email")
    def validate_email(cls, v) -> str:
        return validate_email(v)


class SetPasswordRequest(CamelModel):
    email: EmailStr
    new_password: str
    session: str

    @field_validator("email")
    def validate_email(cls, v) -> str:
        return validate_email(v)

