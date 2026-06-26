from unittest.mock import AsyncMock

import pytest

from app.core.enums.errors import ErrorField
from app.core.exceptions.custom_exceptions import ConflictException
from app.profile.schemas.personal_info.request import PersonalInfoRequest
from app.profile.schemas.personal_info.response import PersonalInfoResponse
from app.profile.views import personal_info_view


@pytest.mark.asyncio
async def test_input_personal_info_success(monkeypatch):
    session = AsyncMock()

    passport_exists_mock = AsyncMock(return_value=False)
    monkeypatch.setattr(personal_info_view, "passport_exists", passport_exists_mock)

    payload = {
        "first_name": "alice",
        "last_name": "smith",
        "middle_name": "jane",
        "passport_id": "AB123456",
        "birth_date": "01\\01\\1990",
    }

    request_model = PersonalInfoRequest(**payload)

    # Act
    result = await personal_info_view.input_personal_info(
        payload=request_model,
        session=session,
    )

    # Assert
    assert isinstance(result, PersonalInfoResponse)
    assert result.valid is True


@pytest.mark.asyncio
async def test_input_personal_info_passport_conflict(monkeypatch):
    # Arrange
    session = AsyncMock()

    passport_exists_mock = AsyncMock(return_value=True)
    monkeypatch.setattr(personal_info_view, "passport_exists", passport_exists_mock)

    payload = {
        "first_name": "Alice",
        "last_name": "Smith",
        "middle_name": "Jane",
        "passport_id": "AB123456",
        "birth_date": "01\\01\\1990",
    }

    request_model = PersonalInfoRequest(**payload)

    expected_exc = ConflictException(
        details={
            ErrorField.PASSPORT_ID: [personal_info_view.build_passport_conflict_error()]
        }
    )

    with pytest.raises(ConflictException) as exc_info:
        await personal_info_view.input_personal_info(
            payload=request_model,
            session=session,
        )

    passport_exists_mock.assert_awaited_once()

    actual_exc = exc_info.value
    assert actual_exc.code == expected_exc.code
    assert actual_exc.message == expected_exc.message
    assert actual_exc.details == expected_exc.details


