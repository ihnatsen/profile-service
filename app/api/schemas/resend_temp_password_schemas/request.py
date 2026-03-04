from pydantic import EmailStr
from app.auth.schemas.base import CamelModel


class ResendTemporaryPasswordRequest(CamelModel):
    email: EmailStr
