from pydantic import BaseModel
from typing import Optional


class SendTemporaryPasswordResponse(BaseModel):
    message: str


class SetPasswordResponse(BaseModel):
    message: str


class InitiateAuthResponse(BaseModel):
    ChallengeName: Optional[str] = None
    Session: Optional[str] = None
