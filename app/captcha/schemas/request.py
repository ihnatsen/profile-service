from pydantic import Field

from app.auth.schemas.base import CamelModel


class CaptchaValidationRequest(CamelModel):
    response: str = Field(..., min_length=1)
    remote_ip: str | None = Field(None, description="User IP address")
