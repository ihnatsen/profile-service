from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.contact_us.email_templates import (
    inquiry_confirmation_template,
    inquiry_team_notification_template,
)
from app.contact_us.models import CustomerInquiry, MarketingSubscription
from app.infrastructure.aws.email_service import email_service
from app.logger import logger


class ContactUsService:
    @staticmethod
    async def create_inquiry(
        *,
        db: AsyncSession,
        user_id: UUID | None,
        name: str,
        email: str,
        subject: str,
        message: str,
        marketing_consent: bool,
    ) -> CustomerInquiry:
        inquiry = CustomerInquiry(
            user_id=user_id,
            user_name=name,
            user_email=email,
            subject=subject,
            message=message,
            marketing_consent=marketing_consent,
        )
        db.add(inquiry)

        existing = await db.scalar(
            select(MarketingSubscription).where(MarketingSubscription.email == email)
        )
        if marketing_consent:
            if existing is None:
                db.add(MarketingSubscription(email=email))
        elif existing is not None:
            # Latest checkbox state should win for the same email.
            await db.execute(
                delete(MarketingSubscription).where(
                    MarketingSubscription.email == email
                )
            )

        # Flush only: caller commits after outbound email succeeds so we do not
        # persist an inquiry when the client receives an error response.
        await db.flush()
        await db.refresh(inquiry)
        return inquiry

    @staticmethod
    async def send_confirmation_email(*, to: str) -> None:
        subject, text, html = inquiry_confirmation_template()
        await email_service.async_send_email(
            to=to, subject=subject, text=text, html=html
        )

    @staticmethod
    async def send_team_notification_email(
        *,
        inquiry: CustomerInquiry,
        team_email: str | None,
    ) -> None:
        if not team_email:
            # Configured later per acceptance criteria note; log and skip.
            logger.info(
                "Customer service team email not configured; skipping notification email."
            )
            return

        submitted_at = (inquiry.created_at or datetime.now(timezone.utc)).astimezone(
            timezone.utc
        )
        submitted_at_iso = submitted_at.isoformat().replace("+00:00", "Z")

        inquiry_name = str(inquiry.user_name)
        inquiry_email = str(inquiry.user_email)
        inquiry_subject = str(inquiry.subject)
        inquiry_message = str(inquiry.message)

        subject, text, html = inquiry_team_notification_template(
            user_id=str(inquiry.user_id) if inquiry.user_id else None,
            name=inquiry_name,
            email=inquiry_email,
            subject_line=inquiry_subject,
            message=inquiry_message,
            submitted_at_iso=submitted_at_iso,
            marketing_consent=bool(inquiry.marketing_consent),
        )

        await email_service.async_send_email(
            to=team_email, subject=subject, text=text, html=html
        )


contact_us_service = ContactUsService()
