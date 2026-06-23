import asyncio
from typing import Any

from app.otp.services.email_service import email_service


async def async_send_email(
    to: str, subject: str, text: str, html: str | None = None
) -> dict[str, Any]:
    return await asyncio.to_thread(email_service.send_email, to, subject, text, html)
