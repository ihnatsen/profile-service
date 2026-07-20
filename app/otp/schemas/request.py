from typing import Literal
from uuid import UUID

from pydantic import field_validator

from app.auth.schemas.base import CamelModel
from app.profile.helpers.contact_info_validators import validate_email


class OTPBase(CamelModel):
    email: str

    @field_validator("email")
    @classmethod
    def _validate_email(cls, v: str) -> str:
        # validate_email returns the email or raises an exception on error
        return validate_email(v)


class OTPGenerateRequest(OTPBase):
    captcha_token: str | None = None


class OTPValidateRequest(OTPBase):
    code: str


class AccountClosureOTPBase(CamelModel):
    account_id: UUID
    purpose: Literal["ACCOUNT_CLOSURE"]


class AccountClosureOTPGenerateRequest(AccountClosureOTPBase):
    captcha_token: str | None = None


class AccountClosureOTPValidateRequest(AccountClosureOTPBase):
    code: str


OTPGenerateBody = OTPGenerateRequest | AccountClosureOTPGenerateRequest
OTPValidateBody = OTPValidateRequest | AccountClosureOTPValidateRequest
