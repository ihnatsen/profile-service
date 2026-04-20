
from app.auth.schemas.base import CamelModel


class SendTemporaryPasswordResponse(CamelModel):
    message: str


class SetPasswordResponse(CamelModel):
    message: str


class SignOutResponse(CamelModel):
    message: str

