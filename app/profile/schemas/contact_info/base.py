from pydantic import Field

from app.auth.schemas.base import CamelModel


class ContactInfoBase(CamelModel):
    email: str = Field(...)
    phone: str = Field(...)
