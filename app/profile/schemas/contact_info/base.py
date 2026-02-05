from pydantic import BaseModel, Field


class ContactInfoBase(BaseModel):
    email: str = Field(...)
    phone: str = Field(...)
