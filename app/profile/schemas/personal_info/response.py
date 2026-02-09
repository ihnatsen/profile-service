from pydantic import BaseModel


class PersonalInfoResponse(BaseModel):
    valid: bool
