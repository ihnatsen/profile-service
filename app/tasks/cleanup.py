"""
Cleanup task for expired temporary user profiles.

Scheduled hourly via AsyncIOScheduler in app/main.py.
Related rows (auth_credentials, consents, addresses) are removed
via DB-level CASCADE constraints.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete

from app.core.config import settings
from app.core.db.database import async_session_local
from app.core.enums.profile_enums import ProfileType
from app.logger import logger
from app.profile.models.user import User


async def delete_expired_temporary_users() -> None:
    """Delete TEMPORARY users whose expiration time has passed."""
    cutoff = datetime.now(tz=timezone.utc) - timedelta(
        hours=settings.TEMP_PASSWORD_EXPIRE_HOURS
    )
    async with async_session_local() as session:
        result = await session.execute(
            delete(User)
            .where(User.profile_type == ProfileType.TEMPORARY)
            .where(User.created_at <= cutoff)
        )
        await session.commit()

    if result.rowcount:
        logger.info("Cleanup: removed %d expired temporary profile(s)", result.rowcount)
