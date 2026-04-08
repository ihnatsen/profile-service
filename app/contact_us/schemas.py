from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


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
    subject: str = Field(..., min_length=1, max_length=200)
    message: str = Field(..., min_length=1, max_length=4000)
    marketingConsent: bool = False


class CreateInquiryResponse(BaseModel):
    message: str
    subtext: str
