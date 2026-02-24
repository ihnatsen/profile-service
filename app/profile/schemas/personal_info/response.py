from app.auth.schemas.base import CamelModel


class PersonalInfoResponse(CamelModel):
    valid: bool

    class Config:
        from_attributes = True
