"""
Unit tests for UserRepository, city_list, health endpoint,
error_helpers, and error mapper.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError

from app.api.repository.user_repository import UserRepository
from app.core.exceptions.custom_exceptions import NotFoundException
from app.core.error_handling.error_helpers import convert_details
from app.core.mappers.error import validation_exception_handler, ERROR_MESSAGES


# ════════════════════════════════════════════════
# UserRepository
# ════════════════════════════════════════════════

@pytest.fixture
def mock_db():
    db = AsyncMock()
    db.add = MagicMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    return db


@pytest.fixture
def repo(mock_db):
    return UserRepository(mock_db)


# ── get_by_email ───────────────────────────────

async def test_get_by_email_returns_user(repo, mock_db):
    fake_user = MagicMock()
    result = MagicMock()
    result.scalar_one_or_none.return_value = fake_user
    mock_db.execute = AsyncMock(return_value=result)

    user = await repo.get_by_email("user@example.com")
    assert user is fake_user


async def test_get_by_email_returns_none_when_not_found(repo, mock_db):
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=result)

    user = await repo.get_by_email("ghost@example.com")
    assert user is None


# ── update_temporary_password ──────────────────

async def test_update_temporary_password_raises_not_found_when_user_missing(repo, mock_db):
    mock_db.get = AsyncMock(return_value=None)

    with pytest.raises(NotFoundException):
        await repo.update_temporary_password(
            user_id=uuid4(),
            hashed_password="hashed",
            expires_at=datetime.now(timezone.utc),
        )


async def test_update_temporary_password_creates_credential_when_missing(repo, mock_db):
    fake_user = MagicMock()
    mock_db.get = AsyncMock(return_value=fake_user)

    # No existing credential
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=result)

    user = await repo.update_temporary_password(
        user_id=uuid4(),
        hashed_password="hashed",
        expires_at=datetime.now(timezone.utc),
    )

    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    assert user is fake_user


async def test_update_temporary_password_updates_existing_credential(repo, mock_db):
    fake_user = MagicMock()
    mock_db.get = AsyncMock(return_value=fake_user)

    # Existing credential
    existing_cred = MagicMock()
    result = MagicMock()
    result.scalar_one_or_none.return_value = existing_cred
    mock_db.execute = AsyncMock(return_value=result)

    expires = datetime.now(timezone.utc)
    await repo.update_temporary_password(
        user_id=uuid4(),
        hashed_password="new_hashed",
        expires_at=expires,
    )

    assert existing_cred.temporary_password_hash == "new_hashed"
    assert existing_cred.temporary_expires_at == expires
    mock_db.add.assert_not_called()
    mock_db.commit.assert_called_once()


# ════════════════════════════════════════════════
# city_list service
# ════════════════════════════════════════════════

from app.api.services.city_list import get_cities_by_prefix


async def test_get_cities_by_prefix_returns_list():
    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = ["Warsaw", "Wroclaw"]
    mock_session.execute = AsyncMock(return_value=mock_result)

    cm = AsyncMock()
    cm.__aenter__ = AsyncMock(return_value=mock_session)
    cm.__aexit__ = AsyncMock(return_value=False)

    with patch("app.api.services.city_list.async_session_local", return_value=cm):
        result = await get_cities_by_prefix("war")

    assert "Warsaw" in result


async def test_get_cities_by_prefix_raises_404_when_no_cities():
    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []
    mock_session.execute = AsyncMock(return_value=mock_result)

    cm = AsyncMock()
    cm.__aenter__ = AsyncMock(return_value=mock_session)
    cm.__aexit__ = AsyncMock(return_value=False)

    with patch("app.api.services.city_list.async_session_local", return_value=cm):
        with pytest.raises(HTTPException) as exc_info:
            await get_cities_by_prefix("xyz")

    assert exc_info.value.status_code == 404


async def test_get_cities_by_prefix_raises_500_on_db_error():
    from sqlalchemy.exc import SQLAlchemyError

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(side_effect=SQLAlchemyError("db error"))

    cm = AsyncMock()
    cm.__aenter__ = AsyncMock(return_value=mock_session)
    cm.__aexit__ = AsyncMock(return_value=False)

    with patch("app.api.services.city_list.async_session_local", return_value=cm):
        with pytest.raises(HTTPException) as exc_info:
            await get_cities_by_prefix("war")

    assert exc_info.value.status_code == 500


# ════════════════════════════════════════════════
# health endpoint
# ════════════════════════════════════════════════

from app.api.endpoints.health import healthcheck


async def test_healthcheck_returns_all_ok():
    mock_session = AsyncMock()
    mock_session.execute = AsyncMock()

    cm = AsyncMock()
    cm.__aenter__ = AsyncMock(return_value=mock_session)
    cm.__aexit__ = AsyncMock(return_value=False)

    mock_redis = AsyncMock()
    mock_redis.ping = AsyncMock()

    with (
        patch("app.api.endpoints.health.async_session_local", return_value=cm),
        patch("app.api.endpoints.health.redis_client", mock_redis),
    ):
        result = await healthcheck()

    assert result["service"] is True
    assert result["db"] is True
    assert result["redis"] is True


async def test_healthcheck_db_fails_returns_false():
    from sqlalchemy.exc import SQLAlchemyError

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(side_effect=SQLAlchemyError("db down"))

    cm = AsyncMock()
    cm.__aenter__ = AsyncMock(return_value=mock_session)
    cm.__aexit__ = AsyncMock(return_value=False)

    mock_redis = AsyncMock()
    mock_redis.ping = AsyncMock()

    with (
        patch("app.api.endpoints.health.async_session_local", return_value=cm),
        patch("app.api.endpoints.health.redis_client", mock_redis),
    ):
        result = await healthcheck()

    assert result["db"] is False
    assert result["redis"] is True


async def test_healthcheck_redis_fails_returns_false():
    from redis.exceptions import RedisError

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock()

    cm = AsyncMock()
    cm.__aenter__ = AsyncMock(return_value=mock_session)
    cm.__aexit__ = AsyncMock(return_value=False)

    mock_redis = AsyncMock()
    mock_redis.ping = AsyncMock(side_effect=RedisError("redis down"))

    with (
        patch("app.api.endpoints.health.async_session_local", return_value=cm),
        patch("app.api.endpoints.health.redis_client", mock_redis),
    ):
        result = await healthcheck()

    assert result["db"] is True
    assert result["redis"] is False


# ════════════════════════════════════════════════
# error_helpers – convert_details
# ════════════════════════════════════════════════

from app.auth.schemas.response import FieldError


def test_convert_details_returns_none_for_empty():
    assert convert_details(None) is None
    assert convert_details({}) is None


def test_convert_details_converts_correctly():
    details = {
        "email": [FieldError(key="email", message="Invalid email")],
    }
    result = convert_details(details)
    assert result is not None
    assert len(result) == 1
    assert result[0].field_name == "email"


def test_convert_details_multiple_fields():
    details = {
        "email": [FieldError(key="email", message="Invalid")],
        "phone": [FieldError(key="phone", message="Invalid")],
    }
    result = convert_details(details)
    assert len(result) == 2
    field_names = {r.field_name for r in result}
    assert "email" in field_names
    assert "phone" in field_names


# ════════════════════════════════════════════════
# error mapper – validation_exception_handler
# ════════════════════════════════════════════════

async def test_validation_exception_handler_returns_400():
    request = MagicMock()
    request.url.path = "/api/profile"

    # Build a fake RequestValidationError
    errors = [
        {
            "loc": ("body", "registrationAddress", "postal_code"),
            "msg": "validation.postalCode.format",
            "type": "value_error",
        }
    ]
    exc = MagicMock(spec=RequestValidationError)
    exc.errors.return_value = errors

    response = await validation_exception_handler(request, exc)
    assert response.status_code == 400


async def test_validation_exception_handler_maps_field_names():
    request = MagicMock()

    errors = [
        {
            "loc": ("body", "registration", "house_number"),
            "msg": "validation.houseNumber",
            "type": "value_error",
        }
    ]
    exc = MagicMock(spec=RequestValidationError)
    exc.errors.return_value = errors

    response = await validation_exception_handler(request, exc)
    import json
    content = json.loads(response.body)
    assert "registrationAddress" in str(content["details"])


async def test_validation_exception_handler_unknown_key():
    request = MagicMock()

    errors = [
        {
            "loc": ("body", "email"),
            "msg": "field required",
            "type": "missing",
        }
    ]
    exc = MagicMock(spec=RequestValidationError)
    exc.errors.return_value = errors

    response = await validation_exception_handler(request, exc)
    import json
    content = json.loads(response.body)
    assert content["code"] == "VALIDATION_ERROR"