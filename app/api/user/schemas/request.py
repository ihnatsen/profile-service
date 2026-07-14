from pydantic import EmailStr, ValidationInfo, field_validator

from app.auth.schemas.base import CamelModel


class SendTemporaryPasswordRequest(CamelModel):
    email: EmailStr


class InitiateAuthRequest(CamelModel):
    email: EmailStr
    password: str
    redirect_target: str | None = None

    @field_validator("password")
    @classmethod
    def password_not_empty(cls, v: str) -> str:
        if not v:
            raise ValueError("Password is required")
        return v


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
