from pydantic import BaseModel, EmailStr


class SendTemporaryPasswordRequest(BaseModel):
    email: EmailStr


class InitiateAuthRequest(BaseModel):
    email: EmailStr
    temporary_password: str


class SetPasswordRequest(BaseModel):
    email: EmailStr
    new_password: str
    session: str
