from pydantic import BaseModel, EmailStr, field_validator, ValidationInfo


class SendTemporaryPasswordRequest(BaseModel):
    email: EmailStr


class InitiateAuthRequest(BaseModel):
    email: EmailStr
    password: str


class SetPasswordRequest(BaseModel):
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
