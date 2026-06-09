"""
Cleanup task for expired temporary user profiles.

Scheduled hourly via AsyncIOScheduler in app/main.py.
Deletes Cognito users first, then RDS rows (CASCADE on related tables).
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import cast
from uuid import UUID

from sqlalchemy import delete, or_, select
from sqlalchemy.engine import CursorResult

from app.core.config import settings
from app.core.db.database import async_session_local
from app.core.enums.profile_enums import ProfileType
from app.profile.models import AuthCredential, User
from app.profile.services.user_delete_service import user_delete_service

logger = logging.getLogger(__name__)


async def _get_expired_temporary_users(session, now, created_cutoff):
    result = await session.execute(
        select(User)
        .outerjoin(AuthCredential, User.id == AuthCredential.user_id)
        .where(User.profile_type == ProfileType.TEMPORARY)  # type: ignore[arg-type]
        .where(
            or_(
                AuthCredential.temporary_expires_at <= now,  # type: ignore[arg-type]
                (
                    AuthCredential.temporary_expires_at.is_(None)  # type: ignore[union-attr]
                    & (User.created_at <= created_cutoff)  # type: ignore[arg-type]
                ),
            )
        )
    )
    return list(result.scalars().unique().all())


async def _delete_cognito_and_collect_ids(users) -> list[UUID]:
    ids_to_delete: list[UUID] = []
    for user in users:
        if await user_delete_service.delete_cognito_for_user_safe(user):
            ids_to_delete.append(cast(UUID, user.id))
    return ids_to_delete


async def delete_expired_temporary_users() -> int:
    """Delete expired TEMPORARY users from Cognito then RDS.

    Expiry is based on ``auth_credentials.temporary_expires_at`` when set,
    otherwise ``users.created_at`` + ``TEMP_PASSWORD_EXPIRE_HOURS``.
    """
    now = datetime.now(tz=timezone.utc)
    created_cutoff = now - timedelta(hours=settings.TEMP_PASSWORD_EXPIRE_HOURS)

    async with async_session_local() as session:
        users = await _get_expired_temporary_users(session, now, created_cutoff)
        if not users:
            return 0

        ids_to_delete = await _delete_cognito_and_collect_ids(users)
        if not ids_to_delete:
            return 0

        db_result: CursorResult = await session.execute(  # type: ignore[assignment]
            delete(User).where(User.id.in_(ids_to_delete))  # type: ignore[arg-type]
        )
        await session.commit()
        deleted = db_result.rowcount or 0

    if deleted:
        logger.info("Cleanup: removed %d expired temporary profile(s)", deleted)
    return deleted
