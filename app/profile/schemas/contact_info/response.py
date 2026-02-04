from pydantic import BaseModel


class ContactInfoResponse(BaseModel):
    valid: bool
