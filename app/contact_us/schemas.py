from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.profile.helpers.contact_info_validators import validate_email


class ContactUsInfoResponse(BaseModel):
    workingHours: dict[str, str]
    address: list[str]
    phone: str
    phoneTelUrl: str
    email: EmailStr
    emailMailtoUrl: str
    googleMapsUrl: str


class CreateInquiryRequest(BaseModel):
    yourName: str = Field(..., min_length=2, max_length=30)
    email: EmailStr
    subject: str = Field(..., min_length=1, max_length=150)
    message: str = Field(..., min_length=1, max_length=2000)
    marketingConsent: bool = False

    @field_validator("yourName", "subject", "message", mode="before")
    @classmethod
    def strip_text_fields(cls, v: Any) -> Any:
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("yourName", mode="before")
    @classmethod
    def normalize_name(cls, v: Any) -> Any:
        if isinstance(v, str):
            return " ".join(part.capitalize() for part in v.split())
        return v

    @field_validator("subject", "message", mode="before")
    @classmethod
    def normalize_sentence_case(cls, v: Any) -> Any:
        if not isinstance(v, str):
            return v
        text = v.strip().lower()
        if not text:
            return text
        # Capitalize first letter and the first letter after sentence-ending punctuation.
        return re.sub(
            r"(^|[.!?]\s+)(\w)", lambda m: f"{m.group(1)}{m.group(2).upper()}", text
        )

    @field_validator("email", mode="before")
    @classmethod
    def strip_email(cls, v: Any) -> Any:
        if isinstance(v, str):
            return validate_email(v.strip().lower())
        return v


class CreateInquiryResponse(BaseModel):
    message: str
    subtext: str
