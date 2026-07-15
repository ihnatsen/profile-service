"""
User Repository.

Encapsulates database operations for User and related entities.
Isolates SQLAlchemy details from business logic (ProfileService).
"""

from datetime import date, datetime
from typing import NoReturn, Sequence, Tuple, cast
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums.profile_enums import AddressType, ConsentType, ProfileType
from app.profile.models import AuthCredential, Consent, User
from app.profile.models.address import Address as AddressModel


def _coerce_address_type_from_str(raw_at: str) -> AddressType | str:
    try:
        return AddressType(raw_at)
    except ValueError:
        pass
    try:
        return AddressType[raw_at]
    except Exception:
        pass
    return raw_at


def _coerce_address_type(raw_at) -> AddressType | str | None:
    if raw_at is None:
        return None
    if isinstance(raw_at, AddressType):
        return raw_at
    if isinstance(raw_at, str):
        return _coerce_address_type_from_str(raw_at)
    return None


def _normalize_address_type(raw_at) -> str | None:
    db_value = _coerce_address_type(raw_at)
    if isinstance(db_value, AddressType):
        return db_value.value
    if isinstance(db_value, str):
        return db_value.lower()
    return None


def _build_integrity_error_details(exc: IntegrityError) -> dict:
    text = str(exc.orig) if getattr(exc, "orig", None) else str(exc)
    if "email" in text.lower():
        return {
            "email": [
                {
                    "key": "validation.body.duplicate",
                    "message": "User account with this email already exists.",
                }
            ]
        }
    if "passport" in text.lower() or "passport_id" in text.lower():
        return {
            "passportId": [
                {
                    "key": "validation.body.duplicate",
                    "message": "User account with this passport ID already exists.",
                }
            ]
        }
    return {"_": [{"key": "db.integrity", "message": text}]}


class UserRepository:
    """Repository for user-related database operations."""

    async def find_by_cognito_sub(
        self, db: AsyncSession, cognito_sub: str
    ) -> User | None:
        result = await db.execute(select(User).where(User.cognito_sub == cognito_sub))
        return result.scalar_one_or_none()

    async def find_by_email(self, db: AsyncSession, email: str) -> User | None:
        result = await db.execute(
            select(User).where(func.lower(User.email) == email.lower())
        )
        return result.scalar_one_or_none()

    async def _clear_temporary_credentials(self, db: AsyncSession, user: User) -> None:
        result = await db.execute(
            select(AuthCredential).where(AuthCredential.user_id == user.id)
        )
        credential = result.scalar_one_or_none()
        if credential is not None:
            setattr(credential, "temporary_password_hash", None)
            setattr(credential, "temporary_expires_at", None)

    async def _update_user_to_permanent(self, db: AsyncSession, user: User) -> User:
        try:
            user.profile_type = ProfileType.PERMANENT
            await self._clear_temporary_credentials(db, user)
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

    async def mark_user_as_permanent(self, db: AsyncSession, email: str) -> User:
        """Promote a temporary profile to permanent after password setup."""
        user = await self.find_by_email(db, email)
        if user is None:
            raise RuntimeError(
                "Password was updated in Cognito, but the local profile was not found."
            )
        return await self._update_user_to_permanent(db, user)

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

    async def _commit_with_rollback(self, db: AsyncSession) -> None:
        try:
            await db.commit()
        except Exception:
            try:
                await db.rollback()
            except Exception:
                pass
            raise

    async def _create_user_entities(
        self,
        db: AsyncSession,
        email: str,
        phone: str,
        profile_type: str,
        temp_password_hash: str,
        temp_expires_at: datetime,
        consents: Sequence[Tuple[ConsentType, datetime, str | None]],
        addresses: list[dict] | None,
        first_name: str | None,
        last_name: str | None,
        middle_name: str | None,
        passport_id: str | None,
        birth_date: date | None,
        cognito_sub: str | None,
    ) -> User:
        had_outer_tx = db.in_transaction()
        tx_ctx = db.begin_nested() if had_outer_tx else db.begin()

        async with tx_ctx:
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
            await self._add_credentials(
                db, cast(UUID, user.id), temp_password_hash, temp_expires_at
            )
            await self._add_consents(db, cast(UUID, user.id), consents)
            if addresses:
                await self._add_addresses(db, cast(UUID, user.id), addresses)

        return user

    async def _handle_integrity_error(
        self, db: AsyncSession, exc: IntegrityError
    ) -> NoReturn:
        try:
            await db.rollback()
        except Exception:
            pass
        raise HTTPException(
            status_code=409,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation Error",
                "details": _build_integrity_error_details(exc),
            },
        )

    async def _handle_sqlalchemy_error(self, db: AsyncSession) -> None:
        import logging as _logging

        try:
            await db.rollback()
        except Exception:
            _logging.exception("Rollback failed")
        _logging.exception("Failed to create user with credentials")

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
        try:
            user = await self._create_user_entities(
                db,
                email,
                phone,
                profile_type,
                temp_password_hash,
                temp_expires_at,
                consents,
                addresses,
                first_name,
                last_name,
                middle_name,
                passport_id,
                birth_date,
                cognito_sub,
            )
            await self._commit_with_rollback(db)
            await db.refresh(user)
            return user
        except IntegrityError as exc:
            await self._handle_integrity_error(db, exc)
        except SQLAlchemyError as exc:
            await self._handle_sqlalchemy_error(db)
            raise exc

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
        for consent_type, accepted_at, consent_version in consents:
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
        for addr in addresses:
            raw_at = addr.get("address_type") or addr.get("type")
            db_value = _normalize_address_type(raw_at)
            addr_record = AddressModel(
                user_id=user_id,
                address_type=db_value,
                street=addr.get("street"),
                house_number=(addr.get("house_number") or addr.get("houseNumber")),
                apartment=addr.get("apartment"),
                country=addr.get("country", "Poland"),
                postal_code=(addr.get("postal_code") or addr.get("postalCode")),
                city=addr.get("city"),
            )
            db.add(addr_record)

    async def find_by_id(self, db: AsyncSession, user_id: UUID) -> User | None:
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()


# Singleton instance
user_repository = UserRepository()
