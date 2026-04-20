from pydantic import EmailStr, field_validator, ValidationInfo

from app.auth.schemas.base import CamelModel


class SendTemporaryPasswordRequest(CamelModel):
    email: EmailStr


class InitiateAuthRequest(CamelModel):
    email: EmailStr
    password: str


class SignOutRequest(CamelModel):
    accessToken: str


class SetPasswordRequest(CamelModel):
    email: EmailStr
    password: str
    confirmPassword: str
    session: str

    @field_validator("confirmPassword")
    def passwords_match(cls, v, info: ValidationInfo):
        password = info.data.get("password")
        if password and v != password:
            raise ValueError("Passwords do not match")
        return v
