from pydantic import Field

from app.auth.schemas.base import CamelModel


class CognitoAuthResult(CamelModel):
    access_token: str = Field(alias="AccessToken")
    expires_in: int = Field(alias="ExpiresIn")
    token_type: str = Field(alias="TokenType")
    refresh_token: str = Field(alias="RefreshToken")


class ValidatePassword(CamelModel):
    min_length: int
    max_length: int
    require_uppercase: bool
    require_lowercase: bool
    require_number: bool
    require_symbol: bool


class AuthenticationResultModel(CamelModel):
    accessToken: str
    expiresIn: int
    refreshToken: str | None = None


class LoginResponse(CamelModel):
    authenticationResult: AuthenticationResultModel | None
    session: str | None
    status: str
    redirect_target: str | None = None
