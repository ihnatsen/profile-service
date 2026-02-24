from pydantic import Field
from typing import Optional

from app.auth.schemas.base import CamelModel


class SendTemporaryPasswordResponse(CamelModel):
    message: str


class SetPasswordResponse(CamelModel):
    message: str


class InitiateAuthResponse(CamelModel):
    challenge_name: Optional[str] = Field(alias="ChallengeName")
    Session: Optional[str] = None
