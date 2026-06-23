"""Canonical user deletion — Cognito then RDS (backend source of truth)."""

import logging
from typing import cast
from uuid import UUID

from botocore.exceptions import ClientError
from sqlalchemy import delete
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.services.auth_service import AuthService
from app.core.enums.errors import ErrorMessage
from app.core.exceptions.custom_exceptions import NotFoundException
from app.profile.models.user import User
from app.profile.services.user_repository_service import user_repository

logger = logging.getLogger(__name__)


class UserDeleteService:
    async def delete_cognito_for_user(self, user: User) -> None:
        """Remove user from Cognito; raises on non-recoverable API errors."""
        cognito_sub = cast(str | None, user.cognito_sub)
        await AuthService.admin_delete_user(str(user.email), cognito_sub)

    async def delete_cognito_for_user_safe(self, user: User) -> bool:
        """Remove user from Cognito. Returns False if delete should be retried later."""
        try:
            await self.delete_cognito_for_user(user)
            return True
        except ClientError:
            logger.exception(
                "Cognito delete failed for %s; will retry later", user.email
            )
            return False
        except Exception:
            logger.exception(
                "Unexpected error deleting Cognito user %s", user.email
            )
            return False

    async def _delete_cognito_or_raise(self, user: User, email: str) -> None:
        try:
            await self.delete_cognito_for_user(user)
        except Exception:
            logger.exception(
                "Failed to delete Cognito user for %s; aborting DB delete",
                email,
            )
            raise

    async def _delete_db_or_critical(self, db: AsyncSession, user: User, email: str) -> None:
        try:
            await self.delete_db_user(db, user)
        except Exception:
            logger.critical(
                "DRIFT: Cognito user %s was deleted but RDS cleanup failed",
                email,
            )
            raise

    async def delete_user_by_email(self, db: AsyncSession, email: str) -> None:
        user = await user_repository.find_by_email(db, email)
        if user is None:
            raise NotFoundException(message=ErrorMessage.USER_NOT_FOUND)

        await self._delete_cognito_or_raise(user, email)
        await self._delete_db_or_critical(db, user, email)

    async def delete_db_user(self, db: AsyncSession, user: User) -> None:
        await db.execute(delete(User).where(User.id == user.id))  # type: ignore[arg-type]
        await db.commit()

    async def delete_db_users_by_ids(
        self, db: AsyncSession, user_ids: list[UUID]
    ) -> int:
        if not user_ids:
            return 0
        db_result: CursorResult = await db.execute(  # type: ignore[assignment]
            delete(User).where(User.id.in_(user_ids))  # type: ignore[arg-type]
        )
        await db.commit()
        return db_result.rowcount or 0


user_delete_service = UserDeleteService()
