"""
User Repository.

Encapsulates database operations for User and related entities.
Isolates SQLAlchemy details from business logic (ProfileService).
"""

from datetime import datetime, date
from uuid import UUID
from typing import cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.profile.models import AuthCredential, Consent, User
from sqlalchemy.exc import SQLAlchemyError

from app.profile.models.address import Address as AddressModel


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
        first_name: str | None = None,
        addresses: list[dict] | None = None,
        last_name: str | None = None,
        middle_name: str | None = None,
        passport_id: str | None = None,
        birth_date: date | None = None,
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
            addresses: List of address dictionaries (optional)

        Returns:
            Created User instance with relationships loaded
        """
        try:
            had_outer_tx = db.in_transaction()
            tx_ctx = db.begin_nested() if had_outer_tx else db.begin()

            async with tx_ctx:
                # Create and persist user row (with optional personal info)
                user = await self._persist_user(
                    db,
                    email,
                    phone,
                    profile_type,
                    first_name=first_name,
                    last_name=last_name,
                    middle_name=middle_name,
                    passport_id=passport_id,
                    birth_date=birth_date,
                )

                # Create credentials and consents for the user
                await self._add_credentials(
                    db,
                    cast(UUID, user.id),
                    temp_password_hash,
                    temp_expires_at,
                )
                await self._add_consents(db, cast(UUID, user.id), consents)
                # Persist addresses if provided
                if addresses:
                    await self._add_addresses(
                        db, cast(UUID, user.id), addresses
                    )

            # Refresh the user with committed state. Ensure we commit the
            # session so the created entities are persisted when callers do not
            # manage transactions themselves.
            try:
                await db.commit()
            except Exception:
                # If commit fails, attempt rollback and re-raise to let the
                # upper layer handle the error.
                try:
                    await db.rollback()
                except Exception:
                    pass
                raise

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
        first_name: str | None = None,
        last_name: str | None = None,
        middle_name: str | None = None,
        passport_id: str | None = None,
        birth_date: date | None = None,
    ) -> User:
        """Create and flush a User row, returning the user instance.

        Accepts optional personal info fields and populates the User row.
        """
        user = User(
            email=email,
            phone=phone,
            profile_type=profile_type,
            first_name=first_name,
            last_name=last_name,
            middle_name=middle_name,
            passport_id=passport_id,
            birth_date=birth_date,
        )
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

    async def _add_addresses(
        self,
        db: AsyncSession,
        user_id: UUID | str,
        addresses: list[dict],
    ) -> None:
        """Persist address records for the created user.

        Expects a list of dicts containing keys matching Address model fields,
        including 'address_type' which should be the AddressType enum value.
        """

        for addr in addresses:
            # address_type may be an AddressType enum or a string.
            # Coerce to a lower-case string (DB enum literal) in all cases.
            at = addr.get("address_type")
            db_value = None
            if at is not None:
                # If it's an enum with .value, use that; otherwise use str()
                raw = getattr(at, "value", None) or str(at)
                try:
                    db_value = raw.lower()
                except Exception:
                    # Fallback to string conversion
                    db_value = str(raw)

            addr_record = AddressModel(
                user_id=user_id,
                address_type=db_value,
                street=addr.get("street"),
                house_number=(
                    addr.get("house_number") or addr.get("houseNumber")
                ),
                apartment=addr.get("apartment"),
                country=addr.get("country", "Poland"),
                postal_code=(
                    addr.get("postal_code") or addr.get("postalCode")
                ),
                city=addr.get("city"),
            )
            db.add(addr_record)


# Singleton instance
user_repository = UserRepository()
