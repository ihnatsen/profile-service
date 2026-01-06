from pydantic import BaseModel, EmailStr
from typing import Optional


class SendTemporaryPasswordRequest(BaseModel):
    email: EmailStr


class SendTemporaryPasswordResponse(BaseModel):
    message: str


class InitiateAuthRequest(BaseModel):
    email: EmailStr
    temporary_password: str


class SetPasswordResponse(BaseModel):
    message: str


class SetPasswordRequest(BaseModel):
    email: EmailStr
    new_password: str
    session: str


class AuthResult(BaseModel):
    AccessToken: str
    ExpiresIn: int
    TokenType: str
    RefreshToken: str


class InitiateAuthResponse(BaseModel):
    ChallengeName: Optional[str] = None
    Session: Optional[str] = None


class ValidatePassword(BaseModel):
    min_length: int
    max_length: int
    require_uppercase: bool
    require_lowercase: bool
    require_number: bool
    require_symbol: bool
