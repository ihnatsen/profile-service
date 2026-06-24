from pydantic import EmailStr, Field, field_validator

from app.auth.schemas.base import CamelModel
from app.profile.helpers.contact_info_validators import validate_email


class ResendTemporaryPasswordRequest(CamelModel):
    email: EmailStr
    captcha_token: str | None = Field(
        None, alias="captchaToken", description="CAPTCHA token from the client"
    )

    @field_validator("email")
    def validate_email_format(cls, value: str) -> str:
        return validate_email(value)
