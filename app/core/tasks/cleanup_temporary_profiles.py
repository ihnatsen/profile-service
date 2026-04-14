"""Background task to auto-clear expired TEMPORARY profiles."""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete
from sqlalchemy.engine import CursorResult

from app.core.config import settings
from app.core.db.database import async_session_local
from app.core.enums.profile_enums import ProfileType
from app.core.tasks.constants import CLEANUP_INTERVAL_SECONDS
from app.profile.models.user import User

logger = logging.getLogger(__name__)


async def delete_expired_temporary_profiles() -> int:
    """Delete TEMPORARY users whose created_at exceeds TEMP_PASSWORD_EXPIRE_HOURS.

    Foreign keys on auth_credentials, consents, and addresses all have
    ondelete="CASCADE", so child rows are removed automatically by the DB.

    Returns the number of deleted rows.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(
        hours=settings.TEMP_PASSWORD_EXPIRE_HOURS
    )
    async with async_session_local() as db:
        result: CursorResult = await db.execute(  # type: ignore[assignment]
            delete(User)
            .where(User.profile_type == ProfileType.TEMPORARY)  # type: ignore[arg-type]
            .where(User.created_at <= cutoff)  # type: ignore[arg-type]
        )
        await db.commit()

    deleted = result.rowcount
    if deleted:
        logger.info("Cleaned up %d expired TEMPORARY profile(s).", deleted)
    return deleted


async def run_cleanup_loop() -> None:
    """Infinite loop that periodically deletes expired TEMPORARY profiles."""
    while True:
        try:
            await delete_expired_temporary_profiles()
        except Exception:
            logger.exception("Error during temporary profile cleanup.")
        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)
