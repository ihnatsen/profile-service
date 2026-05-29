"""
User Repository.

Encapsulates database operations for User and related entities.
Isolates SQLAlchemy details from business logic (ProfileService).
"""

from datetime import datetime, date
from uuid import UUID
from typing import cast, Sequence, Tuple

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.profile.models import AuthCredential, Consent, User
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from fastapi import HTTPException

from app.profile.models.address import Address as AddressModel
from app.core.enums.profile_enums import AddressType, ConsentType, ProfileType


class UserRepository:
    """Repository for user-related database operations."""

    async def find_by_cognito_sub(
        self, db: AsyncSession, cognito_sub: str
    ) -> User | None:
        result = await db.execute(
            select(User).where(User.cognito_sub == cognito_sub)
        )
        return result.scalar_one_or_none()

    async def find_by_email(self, db: AsyncSession, email: str) -> User | None:
        """
        Find user by email address.

        Args:
            db: Database session
            email: Email address to search

        Returns:
            User instance or None if not found
        """
        result = await db.execute(
            select(User).where(func.lower(User.email) == email.lower())
        )
        return result.scalar_one_or_none()

    async def mark_user_as_permanent(
        self, db: AsyncSession, email: str
    ) -> User:
        """Promote a temporary profile to permanent after password setup.

        This keeps the local profile state in sync with Cognito once the user
        successfully completes the NEW_PASSWORD_REQUIRED challenge.
        """
        user = await self.find_by_email(db, email)
        if user is None:
            raise RuntimeError(
                "Password was updated in Cognito, but the local profile was not found."
            )

        try:
            user.profile_type = ProfileType.PERMANENT

            result = await db.execute(
                select(AuthCredential).where(AuthCredential.user_id == user.id)
            )
            credential = result.scalar_one_or_none()
            if credential is not None:
                setattr(credential, "temporary_password_hash", None)
                setattr(credential, "temporary_expires_at", None)

            await db.commit()
            await db.refresh(user)
            return user
        except SQLAlchemyError as exc:
            try:
                await db.rollback()
            except Exception:
                pass
            raise RuntimeError(
                "Password was updated in Cognito, but the local profile could not be updated."
            ) from exc

    async def update_temporary_credentials(
        self,
        db: AsyncSession,
        user_id: UUID,
        temp_password_hash: str,
        temp_expires_at: datetime,
    ) -> None:
        """Update stored temporary password metadata after Cognito rotation."""
        result = await db.execute(
            select(AuthCredential).where(AuthCredential.user_id == user_id)
        )
        credential = result.scalar_one_or_none()
        if credential is None:
            credential = AuthCredential(
                user_id=user_id,
                temporary_password_hash=temp_password_hash,
                temporary_expires_at=temp_expires_at,
            )
            db.add(credential)
        else:
            setattr(credential, "temporary_password_hash", temp_password_hash)
            setattr(credential, "temporary_expires_at", temp_expires_at)
        await db.commit()

    async def create_user_with_credentials(
        self,
        db: AsyncSession,
        email: str,
        phone: str,
        profile_type: str,
        temp_password_hash: str,
        temp_expires_at: datetime,
        consents: Sequence[Tuple[ConsentType, datetime, str | None]],
        first_name: str | None = None,
        addresses: list[dict] | None = None,
        last_name: str | None = None,
        middle_name: str | None = None,
        passport_id: str | None = None,
        birth_date: date | None = None,
        cognito_sub: str | None = None,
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
                    cognito_sub=cognito_sub,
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
        except IntegrityError as exc:
            # Map DB unique constraint violations to 409 Conflict with a
            # structured detail object expected by the API clients.
            try:
                await db.rollback()
            except Exception:
                pass

            text = str(exc.orig) if getattr(exc, "orig", None) else str(exc)
            if "email" in text.lower():
                details = {
                    "email": [
                        {
                            "key": "validation.body.duplicate",
                            "message": (
                                "User account with this email already "
                                "exists."
                            ),
                        }
                    ]
                }
            elif "passport" in text.lower() or "passport_id" in text.lower():
                details = {
                    "passportId": [
                        {
                            "key": "validation.body.duplicate",
                            "message": (
                                "User account with this passport ID "
                                "already exists."
                            ),
                        }
                    ]
                }
            else:
                details = {"_": [{"key": "db.integrity", "message": text}]}

            raise HTTPException(
                status_code=409,
                detail={
                    "code": "VALIDATION_ERROR",
                    "message": "Validation Error",
                    "details": details,
                },
            )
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
        cognito_sub: str | None = None,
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
            cognito_sub=cognito_sub,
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
        consents: Sequence[Tuple[ConsentType, datetime, str | None]],
    ) -> None:
        """Persist consent records for the created user.

        The repository expects `consents` as a list of (ConsentType, datetime)
        tuples. ConsentType enum values are assigned to the model to match
        the DB enum type.
        """
        for consent_type, accepted_at, consent_version in consents:
            # consent_type is a ConsentType enum; pass its value to the model
            consent_record = Consent(
                user_id=user_id,
                consent_type=consent_type,
                consent_version=consent_version,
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
            # address_type may be provided as an AddressType enum, a name
            # (e.g., 'REGISTRATION') or a value (e.g., 'registration').
            # Try to coerce to AddressType member; fall back to raw string
            # if not possible.
            raw_at = addr.get("address_type") or addr.get("type")
            db_value: AddressType | str | None = None
            if raw_at is not None:
                if isinstance(raw_at, AddressType):
                    db_value = raw_at
                elif isinstance(raw_at, str):
                    # try by value then by name
                    try:
                        db_value = AddressType(raw_at)
                    except ValueError:
                        try:
                            db_value = AddressType[raw_at]
                        except Exception:
                            db_value = raw_at

            if isinstance(db_value, AddressType):
                db_value = db_value.value
            elif isinstance(db_value, str):
                db_value = db_value.lower()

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
