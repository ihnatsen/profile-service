from pydantic import BaseModel, Field


class AuthResult(BaseModel):
    access_token: str = Field(alias="AccessToken")
    expires_in: int = Field(alias="ExpiresIn")
    token_type: str = Field(alias="TokenType")
    refresh_token: str = Field(alias="RefreshToken")


class ValidatePassword(BaseModel):
    min_length: int
    max_length: int
    require_uppercase: bool
    require_lowercase: bool
    require_number: bool
    require_symbol: bool


class AuthenticationResultModel(BaseModel):
    accessToken: str
    expiresIn: int
    refreshToken: str | None = None


class LoginResponse(BaseModel):
    authenticationResult: AuthenticationResultModel | None
    session: str | None
    status: str
