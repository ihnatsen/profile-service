from app.auth.schemas.base import CamelModel


class OTPBase(CamelModel):
    identifier: str


class OTPGenerateRequest(OTPBase):
    ...


class OTPValidateRequest(OTPBase):
    otp: str
