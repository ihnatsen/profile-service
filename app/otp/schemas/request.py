from app.auth.schemas.base import CamelModel


class OTPGenerateRequest(CamelModel):
    identifier: str  # email or other unique identifier


class OTPValidateRequest(CamelModel):
    identifier: str
    otp: str