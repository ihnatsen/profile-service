from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.aws.email_service import email_service
from app.notifications.schemas import AccountClosureRequestedNotification
from app.notifications.templates import account_closure_requested_template
from app.profile.services.user_repository_service import user_repository


class AccountClosureNotificationService:
    async def send_account_closure_requested_notification(
        self, db: AsyncSession, payload: AccountClosureRequestedNotification
    ) -> None:
        user = await user_repository.find_by_id(db, payload.user_id)
        if user is None:
            raise LookupError("Notification recipient was not found")
        subject, text, html = account_closure_requested_template(
            account_id=str(payload.account_id),
            requested_at=payload.requested_at,
            expires_at=payload.expires_at,
        )
        await email_service.async_send_email(
            to=cast(str, user.email), subject=subject, text=text, html=html
        )


account_closure_notification_service = AccountClosureNotificationService()
