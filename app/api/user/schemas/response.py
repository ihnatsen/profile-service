from pydantic import BaseModel, Field
from typing import Optional


class SendTemporaryPasswordResponse(BaseModel):
    message: str


class SetPasswordResponse(BaseModel):
    message: str


class InitiateAuthResponse(BaseModel):
    challenge_name: Optional[str] = Field(alias="ChallengeName")
    Session: Optional[str] = None
