"""
Unit tests for UserRepository.

Database (AsyncSession) is fully mocked — no real DB connection needed.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch, call
from datetime import datetime, date
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.profile.services.user_repository_service import UserRepository
from app.core.enums.profile_enums import ConsentType, AddressType


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def repo():
    return UserRepository()


@pytest.fixture
def mock_db():
    db = AsyncMock()
    db.in_transaction.return_value = False
    db.flush = AsyncMock()
    db.add = MagicMock()

    from unittest.mock import MagicMock as MM
    cm = MM()
    cm.__aenter__ = AsyncMock(return_value=None)
    cm.__aexit__ = AsyncMock(return_value=False)
    db.begin = MagicMock(return_value=cm)
    db.begin_nested = MagicMock(return_value=cm)
    return db


def _make_consents(*types):
    return [(t, datetime.utcnow(), None) for t in types]


# ──────────────────────────────────────────────
# find_by_email
# ──────────────────────────────────────────────


async def test_find_by_email_returns_user(repo, mock_db):
    fake_user = MagicMock()
    result_mock = MagicMock()
    result_mock.scalar_one_or_none.return_value = fake_user
    mock_db.execute = AsyncMock(return_value=result_mock)

    result = await repo.find_by_email(mock_db, "user@example.com")

    assert result is fake_user



async def test_find_by_email_returns_none_when_not_found(repo, mock_db):
    result_mock = MagicMock()
    result_mock.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=result_mock)

    result = await repo.find_by_email(mock_db, "missing@example.com")

    assert result is None



async def test_find_by_email_uses_case_insensitive_query(repo, mock_db):
    result_mock = MagicMock()
    result_mock.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=result_mock)

    await repo.find_by_email(mock_db, "USER@EXAMPLE.COM")

    mock_db.execute.assert_called_once()


# ──────────────────────────────────────────────
# _persist_user
# ──────────────────────────────────────────────


async def test_persist_user_creates_user_object(repo, mock_db):
    mock_db.flush = AsyncMock()

    user = await repo._persist_user(
        mock_db,
        email="test@example.com",
        phone="+48123456789",
        profile_type="TEMPORARY",
        first_name="John",
        last_name="Doe",
    )

    mock_db.add.assert_called_once()
    mock_db.flush.assert_called_once()
    assert user.email == "test@example.com"
    assert user.phone == "+48123456789"
    assert user.first_name == "John"
    assert user.last_name == "Doe"



async def test_persist_user_optional_fields_default_none(repo, mock_db):
    mock_db.flush = AsyncMock()

    user = await repo._persist_user(
        mock_db,
        email="test@example.com",
        phone="+48123456789",
        profile_type="TEMPORARY",
    )

    assert user.first_name is None
    assert user.last_name is None
    assert user.middle_name is None
    assert user.passport_id is None
    assert user.birth_date is None


# ──────────────────────────────────────────────
# _add_credentials
# ──────────────────────────────────────────────


async def test_add_credentials_adds_auth_credential(repo, mock_db):
    user_id = uuid4()
    expires_at = datetime.utcnow()

    await repo._add_credentials(mock_db, user_id, "hashed_pass", expires_at)

    mock_db.add.assert_called_once()
    added_obj = mock_db.add.call_args[0][0]
    assert str(added_obj.user_id) == str(user_id)
    assert added_obj.temporary_password_hash == "hashed_pass"
    assert added_obj.temporary_expires_at == expires_at


# ──────────────────────────────────────────────
# _add_consents
# ──────────────────────────────────────────────


async def test_add_consents_adds_one_consent(repo, mock_db):
    user_id = uuid4()
    consents = _make_consents(ConsentType.BANKING_AGREEMENT)

    await repo._add_consents(mock_db, user_id, consents)

    assert mock_db.add.call_count == 1



async def test_add_consents_adds_multiple_consents(repo, mock_db):
    user_id = uuid4()
    consents = _make_consents(
        ConsentType.BANKING_AGREEMENT,
        ConsentType.PRIVACY_POLICY,
        ConsentType.TERMS_AND_CONDITIONS,
    )

    await repo._add_consents(mock_db, user_id, consents)

    assert mock_db.add.call_count == 3



async def test_add_consents_stores_consent_version(repo, mock_db):
    user_id = uuid4()
    consents = [(ConsentType.BANKING_AGREEMENT, datetime.utcnow(), "v1.2")]

    await repo._add_consents(mock_db, user_id, consents)

    added_obj = mock_db.add.call_args[0][0]
    assert added_obj.consent_version == "v1.2"


# ──────────────────────────────────────────────
# _add_addresses
# ──────────────────────────────────────────────


async def test_add_addresses_registration_type(repo, mock_db):
    user_id = uuid4()
    addresses = [
        {
            "address_type": AddressType.REGISTRATION,
            "street": "Main St",
            "house_number": "1",
            "apartment": None,
            "country": "Poland",
            "postal_code": "00-001",
            "city": "Warsaw",
        }
    ]

    await repo._add_addresses(mock_db, user_id, addresses)

    mock_db.add.assert_called_once()
    added = mock_db.add.call_args[0][0]
    assert added.address_type == "registration"
    assert added.street == "Main St"
    assert added.city == "Warsaw"



async def test_add_addresses_string_type_lowercased(repo, mock_db):
    user_id = uuid4()
    addresses = [
        {
            "address_type": "BILLING",
            "street": "Second St",
            "house_number": "2",
            "apartment": "3A",
            "country": "Poland",
            "postal_code": "00-002",
            "city": "Krakow",
        }
    ]

    await repo._add_addresses(mock_db, user_id, addresses)

    added = mock_db.add.call_args[0][0]
    assert added.address_type == "billing"



async def test_add_addresses_multiple(repo, mock_db):
    user_id = uuid4()
    addresses = [
        {"address_type": AddressType.REGISTRATION, "street": "A", "house_number": "1",
         "apartment": None, "country": "Poland", "postal_code": "00-001", "city": "Warsaw"},
        {"address_type": AddressType.BILLING, "street": "B", "house_number": "2",
         "apartment": None, "country": "Poland", "postal_code": "00-002", "city": "Krakow"},
    ]

    await repo._add_addresses(mock_db, user_id, addresses)

    assert mock_db.add.call_count == 2


# ──────────────────────────────────────────────
# create_user_with_credentials – integrity error (email duplicate)
# ──────────────────────────────────────────────


async def test_create_user_with_credentials_email_integrity_error(repo, mock_db):
    # Simulate IntegrityError on commit with "email" in message
    orig = Exception("duplicate key value violates unique constraint: email")
    mock_db.commit = AsyncMock(side_effect=IntegrityError("email", {}, orig))
    mock_db.rollback = AsyncMock()

    with pytest.raises(HTTPException) as exc_info:
        await repo.create_user_with_credentials(
            db=mock_db,
            email="dup@example.com",
            phone="+48123456789",
            profile_type="TEMPORARY",
            temp_password_hash="hash",
            temp_expires_at=datetime.utcnow(),
            consents=_make_consents(ConsentType.BANKING_AGREEMENT),
        )

    assert exc_info.value.status_code == 409
    assert "email" in exc_info.value.detail["details"]



async def test_create_user_with_credentials_passport_integrity_error(repo, mock_db):
    orig = Exception("duplicate key value violates unique constraint: passport_id")
    mock_db.commit = AsyncMock(side_effect=IntegrityError("passport_id", {}, orig))
    mock_db.rollback = AsyncMock()

    with pytest.raises(HTTPException) as exc_info:
        await repo.create_user_with_credentials(
            db=mock_db,
            email="test@example.com",
            phone="+48123456789",
            profile_type="TEMPORARY",
            temp_password_hash="hash",
            temp_expires_at=datetime.utcnow(),
            consents=_make_consents(ConsentType.BANKING_AGREEMENT),
            passport_id="ABC1234567",
        )

    assert exc_info.value.status_code == 409
    assert "passportId" in exc_info.value.detail["details"]



async def test_create_user_with_credentials_generic_integrity_error(repo, mock_db):
    orig = Exception("some other constraint violation")
    mock_db.commit = AsyncMock(side_effect=IntegrityError("other", {}, orig))
    mock_db.rollback = AsyncMock()

    with pytest.raises(HTTPException) as exc_info:
        await repo.create_user_with_credentials(
            db=mock_db,
            email="test@example.com",
            phone="+48123456789",
            profile_type="TEMPORARY",
            temp_password_hash="hash",
            temp_expires_at=datetime.utcnow(),
            consents=_make_consents(ConsentType.BANKING_AGREEMENT),
        )

    assert exc_info.value.status_code == 409
    assert "_" in exc_info.value.detail["details"]



async def test_create_user_with_credentials_sqlalchemy_error_raises(repo, mock_db):
    mock_db.commit = AsyncMock(side_effect=SQLAlchemyError("db error"))
    mock_db.rollback = AsyncMock()

    with pytest.raises(SQLAlchemyError):
        await repo.create_user_with_credentials(
            db=mock_db,
            email="test@example.com",
            phone="+48123456789",
            profile_type="TEMPORARY",
            temp_password_hash="hash",
            temp_expires_at=datetime.utcnow(),
            consents=_make_consents(ConsentType.BANKING_AGREEMENT),
        )

    mock_db.rollback.assert_called()
