"""
Unit tests for UserRepository, city_list, health endpoint,
error_helpers, and error mapper.
"""

from app.api.endpoints.health import healthcheck
from app.api.services.city_list import get_cities_by_prefix
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError

from app.api.repository.user_repository import UserRepository
from app.core.exceptions.custom_exceptions import NotFoundException
from app.core.error_handling.error_helpers import convert_details
from app.core.mappers.error import validation_exception_handler
from app.auth.schemas.response import FieldError
from app.tests.factories.factories import UserFactory


@pytest.fixture
def mock_db():
    """Provide a mocked AsyncSession with add, commit, and refresh helpers."""
    db = AsyncMock()
    db.add = MagicMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    return db


@pytest.fixture
def repo(mock_db):
    """Provide a UserRepository backed by a mocked AsyncSession."""
    return UserRepository(mock_db)


async def test_get_by_email_returns_user(repo, mock_db):
    """Should return the user object when a matching email is found."""
    fake_user = UserFactory.build()
    result = MagicMock()
    result.scalar_one_or_none.return_value = fake_user
    mock_db.execute = AsyncMock(return_value=result)

    user = await repo.get_by_email("user@example.com")
    assert user is fake_user


async def test_get_by_email_returns_none_when_not_found(repo, mock_db):
    """Should return None when no user matches the given email."""
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=result)

    user = await repo.get_by_email("ghost@example.com")
    assert user is None


async def test_update_temporary_password_raises_not_found_when_user_missing(repo, mock_db):
    """Should raise NotFoundException when the user_id does not exist in the DB."""
    mock_db.get = AsyncMock(return_value=None)

    with pytest.raises(NotFoundException):
        await repo.update_temporary_password(
            user_id=uuid4(),
            hashed_password="hashed",
            expires_at=datetime.now(timezone.utc),
        )


async def test_update_temporary_password_creates_credential_when_missing(repo, mock_db):
    """Should create a new credential record when none exists for the user."""
    fake_user = UserFactory.build()
    mock_db.get = AsyncMock(return_value=fake_user)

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
    """Should update the existing credential in place without adding a new record."""
    fake_user = UserFactory.build()
    mock_db.get = AsyncMock(return_value=fake_user)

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


async def test_get_cities_by_prefix_returns_list():
    """Should return a list containing matching city names."""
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
    """Should raise HTTP 404 when no cities match the given prefix."""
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
    """Should raise HTTP 500 when a database error occurs during the query."""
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


async def test_healthcheck_returns_all_ok():
    """Should return service, db, and redis all True when everything is healthy."""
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
    """Should return db=False and redis=True when the database is unavailable."""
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
    """Should return db=True and redis=False when Redis is unavailable."""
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


def test_convert_details_returns_none_for_empty():
    """Should return None when details is None or an empty dict."""
    assert convert_details(None) is None
    assert convert_details({}) is None


def test_convert_details_converts_correctly():
    """Should convert a single-field details dict into a list with one entry."""
    details = {
        "email": [FieldError(key="email", message="Invalid email")],
    }
    result = convert_details(details)
    assert result is not None
    assert len(result) == 1
    assert result[0].field_name == "email"


def test_convert_details_multiple_fields():
    """Should convert a multi-field details dict into a list with one entry per field."""
    details = {
        "email": [FieldError(key="email", message="Invalid")],
        "phone": [FieldError(key="phone", message="Invalid")],
    }
    result = convert_details(details)
    assert len(result) == 2
    field_names = {r.field_name for r in result}
    assert "email" in field_names
    assert "phone" in field_names


async def test_validation_exception_handler_returns_400():
    """Should return HTTP 400 for a request validation error on a profile path."""
    request = MagicMock()
    request.url.path = "/api/profile"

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
    """Should map snake_case field names to camelCase in the error response details."""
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
    """Should return a VALIDATION_ERROR code for unknown or missing fields."""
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
