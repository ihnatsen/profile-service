"""Background task to auto-clear expired TEMPORARY profiles.

Delegates to ``app.tasks.cleanup`` so Cognito and RDS stay in sync.
"""

import asyncio
import logging

from app.core.tasks.constants import CLEANUP_INTERVAL_SECONDS
from app.tasks.cleanup import delete_expired_temporary_users

logger = logging.getLogger(__name__)


async def delete_expired_temporary_profiles() -> int:
    """Delete expired TEMPORARY users (Cognito + RDS)."""
    return await delete_expired_temporary_users()


async def run_cleanup_loop() -> None:
    """Infinite loop that periodically deletes expired TEMPORARY profiles."""
    while True:
        try:
            await delete_expired_temporary_profiles()
        except Exception:
            logger.exception("Error during temporary profile cleanup.")
        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)
