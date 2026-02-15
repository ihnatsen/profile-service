from pydantic import BaseModel, EmailStr


class ForgotPasswordSchema(BaseModel):
    email: EmailStr

class ConfirmPasswordSchema(BaseModel):
    email: EmailStr
    code: str
    new_password: str
