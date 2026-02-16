"""
User Repository.

Encapsulates database operations for User and related entities.
Isolates SQLAlchemy details from business logic (ProfileService).
"""

from datetime import datetime
from uuid import UUID
from typing import cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.profile.models import AuthCredential, Consent, User
from sqlalchemy.exc import SQLAlchemyError


class UserRepository:
    """Repository for user-related database operations."""

    async def find_by_email(self, db: AsyncSession, email: str) -> User | None:
        """
        Find user by email address.

        Args:
            db: Database session
            email: Email address to search

        Returns:
            User instance or None if not found
        """
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def create_user_with_credentials(
        self,
        db: AsyncSession,
        email: str,
        phone: str,
        profile_type: str,
        temp_password_hash: str,
        temp_expires_at: datetime,
        consents: list[tuple[str, datetime]],
    ) -> User:
        """
        Create user with authentication credentials and consents.

        Encapsulates complex multi-table creation logic.
        Implements US 1.1.5: Create temporary profile with credentials.

        Args:
            db: Database session
            email: User email
            phone: User phone
            profile_type: ProfileType enum value
            temp_password_hash: Hashed temporary password
            temp_expires_at: Password expiration timestamp
            consents: List of (consent_type, accepted_at) tuples

        Returns:
            Created User instance with relationships loaded

        Note:
            This method handles transaction management internally.
        """
        try:
            had_outer_tx = db.in_transaction()
            tx_ctx = db.begin_nested() if had_outer_tx else db.begin()

            async with tx_ctx:
                # Create user row and persist it
                user = await self._persist_user(db, email, phone, profile_type)

                # Create credentials and consents for the user
                await self._add_credentials(
                    db,
                    cast(UUID, user.id),
                    temp_password_hash,
                    temp_expires_at,
                )
                await self._add_consents(db, cast(UUID, user.id), consents)

            # If we used a nested transaction because an outer transaction
            # already existed (often started implicitly by a SELECT), commit
            # the outer transaction now so the nested changes are persisted.
            if had_outer_tx:
                await db.commit()

            # Refresh the user with committed state
            await db.refresh(user)
            return user
        except SQLAlchemyError:
            # If we started the transaction, rollback; otherwise, propagate
            try:
                await db.rollback()
            except Exception:
                # If rollback itself fails, log to root
                import logging as _logging

                _logging.exception("Rollback failed")
            import logging as _logging

            _logging.exception("Failed to create user with credentials")
            raise

    async def _persist_user(
        self,
        db: AsyncSession,
        email: str,
        phone: str,
        profile_type: str,
    ) -> User:
        """Create and flush a User row, returning the user instance.
        """
        user = User(email=email, phone=phone, profile_type=profile_type)
        db.add(user)
        await db.flush()
        return user

    async def _add_credentials(
        self,
        db: AsyncSession,
        user_id: UUID | str,
        temp_password_hash: str,
        temp_expires_at: datetime,
    ) -> None:
        """Add an AuthCredential row for the given user id.
        """
        cred = AuthCredential(
            user_id=user_id,
            temporary_password_hash=temp_password_hash,
            temporary_expires_at=temp_expires_at,
        )
        db.add(cred)

    async def _add_consents(
        self,
        db: AsyncSession,
        user_id: UUID | str,
        consents: list[tuple[str, datetime]],
    ) -> None:
        """Persist consent records for the created user.
        """
        for consent_type, accepted_at in consents:
            consent_record = Consent(
                user_id=user_id,
                consent_type=consent_type,
                accepted_at=accepted_at,
            )
            db.add(consent_record)


# Singleton instance
user_repository = UserRepository()
