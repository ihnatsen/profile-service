from pydantic import BaseModel


class ContactValidationResponse(BaseModel):
    valid: bool
