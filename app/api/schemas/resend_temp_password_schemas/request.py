from pydantic import EmailStr, BaseModel


class ResendTemporaryPasswordRequest(BaseModel):
    email: EmailStr
