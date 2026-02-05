from pydantic import BaseModel, Field
from typing import Optional


class PersonalInfoBase(BaseModel):
    first_name: str = Field(...)
    last_name: str = Field(...)
    middle_name: Optional[str] = Field(None)
    passport_id: str = Field(...)
    birth_date: str
