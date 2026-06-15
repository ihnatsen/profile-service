from typing import Optional

from pydantic import Field

from app.auth.schemas.base import CamelModel


class PersonalInfoBase(CamelModel):
    first_name: str = Field(...)
    last_name: str = Field(...)
    middle_name: Optional[str] = Field(None)
    passport_id: str = Field(...)
    birth_date: str
