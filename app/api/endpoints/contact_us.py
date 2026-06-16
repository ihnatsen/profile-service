from __future__ import annotations

from fastapi import APIRouter, Depends
from starlette import status

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.contact_us_constants import BANK_CONTACT_INFO
from app.contact_us.schemas import (
    ContactUsInfoResponse,
    CreateInquiryRequest,
    CreateInquiryResponse,
)
from app.services.contact_us.service import contact_us_service
from app.core.config import settings
from app.core.db.deps import get_db


router = APIRouter(prefix="/contact-us", tags=["Contact Us"])


@router.get(
    "/info",
    response_model=ContactUsInfoResponse,
    status_code=status.HTTP_200_OK,
)
async def get_contact_us_info() -> ContactUsInfoResponse:
    info = BANK_CONTACT_INFO
    return ContactUsInfoResponse(
        workingHours=info.working_hours,
        address=info.address_lines,
        phone=info.phone_display,
        phoneTelUrl=info.tel_url,
        email=info.email,
        emailMailtoUrl=info.mailto_url,
        googleMapsUrl=info.google_maps_url,
    )


@router.post(
    "/inquiries",
    response_model=CreateInquiryResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_inquiry(
    payload: CreateInquiryRequest,
    db: AsyncSession = Depends(get_db),
) -> CreateInquiryResponse:
    inquiry = await contact_us_service.create_inquiry(
        db=db,
        user_id=None,  # visitor flow; can be wired to auth later
        name=payload.yourName,
        email=str(payload.email),
        subject=payload.subject,
        message=payload.message,
        marketing_consent=bool(payload.marketingConsent),
    )

    try:
        # Team email first when configured: avoids sending user confirmation
        # then failing team send while DB is still uncommitted.
        team_email = getattr(settings, "customer_service_team_email", None)
        await contact_us_service.send_team_notification_email(
            inquiry=inquiry,
            team_email=team_email,
        )
        await contact_us_service.send_confirmation_email(to=str(inquiry.user_email))
        await db.commit()
        await db.refresh(inquiry)
    except Exception:
        await db.rollback()
        raise

    return CreateInquiryResponse(
        message="Message sent",
        subtext="Our team will get back to you within 24 hours with a response.",
    )
