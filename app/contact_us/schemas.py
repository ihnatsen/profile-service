from __future__ import annotations

from typing import Any

from pydantic import BaseModel, EmailStr, Field, field_validator


class ContactUsInfoResponse(BaseModel):
    workingHours: dict[str, str]
    address: list[str]
    phone: str
    phoneTelUrl: str
    email: EmailStr
    emailMailtoUrl: str
    googleMapsUrl: str


class CreateInquiryRequest(BaseModel):
    yourName: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    subject: str = Field(..., min_length=1, max_length=100)
    message: str = Field(..., min_length=1, max_length=5000)
    marketingConsent: bool = False

    @field_validator("yourName", "subject", "message", mode="before")
    @classmethod
    def strip_text_fields(cls, v: Any) -> Any:
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("email", mode="before")
    @classmethod
    def strip_email(cls, v: Any) -> Any:
        if isinstance(v, str):
            return v.strip().lower()
        return v


class CreateInquiryResponse(BaseModel):
    message: str
    subtext: str
