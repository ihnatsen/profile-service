import pytest
from unittest.mock import AsyncMock

from app.profile.views import personal_info_view
from app.profile.schemas.personal_info.request import PersonalInfoRequest
from app.profile.schemas.personal_info.response import PersonalInfoResponse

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


