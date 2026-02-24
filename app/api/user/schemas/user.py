from pydantic import Field

from app.auth.schemas.base import CamelModel


class AuthResult(CamelModel):
    access_token: str = Field(alias="AccessToken")
    expires_in: int = Field(alias="ExpiresIn")
    token_type: str = Field(alias="TokenType")
    refresh_token: str = Field(alias="RefreshToken")

