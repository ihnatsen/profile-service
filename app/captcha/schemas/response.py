from datetime import datetime

from pydantic import Field

from app.auth.schemas.base import CamelModel


class CaptchaValidationResponse(CamelModel):
    success: bool
    challenge_ts: datetime | None = None
    hostname: str | None = None
    error_codes: list[str] = Field(default_factory=list)
    score: float | None = Field(None, ge=0.0, le=1.0)
    action: str | None = None

    class Config:
        populate_by_name = True
