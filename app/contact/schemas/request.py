from pydantic import BaseModel


class ContactInfoRequest(BaseModel):
    email: str
    phone: str
