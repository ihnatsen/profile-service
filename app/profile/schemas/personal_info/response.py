from pydantic import BaseModel


class PersonalInfoResponse(BaseModel):
    valid: bool

    class Config:
        from_attributes = True
