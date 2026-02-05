import pytest
from unittest.mock import AsyncMock

from app.profile.views import personal_info_view
from app.profile.schemas.personal_info.request import PersonalInfoRequest
from app.profile.schemas.personal_info.response import PersonalInfoResponse
from app.core.exceptions.custom_exceptions import ConflictException
from app.core.enums.errors import ErrorCategory, ErrorReason, ErrorField
from app.core.error_handling.error_builder import ErrorDetailBuilder

@pytest.mark.asyncio
async def test_input_personal_info_success(monkeypatch):
    session = AsyncMock()

    passport_exists_mock = AsyncMock(return_value=False)
    monkeypatch.setattr(
        personal_info_view, "passport_exists", passport_exists_mock
    )

    payload = {
        "first_name": "alice",
        "last_name": "smith",
        "middle_name": "jane",
        "passport_id": "ab123456",
        "birth_date": "01/01/1990",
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
    monkeypatch.setattr(
        personal_info_view, "passport_exists", passport_exists_mock
    )

    payload = {
        "first_name": "Alice",
        "last_name": "Smith",
        "middle_name": "Jane",
        "passport_id": "AB123456",
        "birth_date": "01/01/1990",
    }

    request_model = PersonalInfoRequest(**payload)

    # Act + Assert
    with pytest.raises(ConflictException) as exc_info:
        await personal_info_view.input_personal_info(
            payload=request_model,
            session=session,
        )

    passport_exists_mock.assert_awaited_once()

    expected_exc = ConflictException(details={
            ErrorField.PASSPORT_ID:[
                ErrorDetailBuilder.create(
                    ErrorCategory.CONFLICT,
                    ErrorField.PASSPORT_ID,
                    ErrorReason.ALREADY_EXISTS,
                    "User account with this passport ID already exists. Enter another passport ID or log in."
                )
            ]
        })

    # ---- act ----
    with pytest.raises(ConflictException) as exc_info:
        await personal_info_view.input_personal_info(
            payload=request_model,
            session=session,
        )

    actual_exc = exc_info.value

    # ---- assert semantic equality ----
    assert actual_exc.code == expected_exc.code
    assert actual_exc.message == expected_exc.message
    assert actual_exc.details == expected_exc.details

