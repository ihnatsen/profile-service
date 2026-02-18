from pydantic import BaseModel, EmailStr, field_validator
from app.profile.helpers.contact_info_validators import validate_email

class SendTemporaryPasswordRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    def validate_email(cls, v) -> str:
        return validate_email(v)


class InitiateAuthRequest(BaseModel):
    email: EmailStr
    temporary_password: str

    @field_validator("email")
    def validate_email(cls, v) -> str:
        return validate_email(v)


class SetPasswordRequest(BaseModel):
    email: EmailStr
    new_password: str
    session: str

    @field_validator("email")
    def validate_email(cls, v) -> str:
        return validate_email(v)

