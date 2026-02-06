from pydantic import BaseModel


class PersonalInfoResponse(BaseModel):
    valid: bool

    class Config:
        orm_mode = True
