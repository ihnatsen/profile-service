import json
from unittest.mock import AsyncMock

import pytest
from starlette import status

from app.otp.exceptions import OTPExpiredError, OTPInvalidError, OTPLockedError
from app.otp.schemas.request import OTPGenerateRequest, OTPValidateRequest
from app.otp.views import otp_view


@pytest.mark.asyncio
async def test_verify_returns_bad_request_for_invalid_otp(monkeypatch):
    validate_mock = AsyncMock(
        side_effect=OTPInvalidError(
            "Invalid OTP code",
            attempts_remaining=2,
        )
    )
    monkeypatch.setattr(otp_view.OTPService, "validate", validate_mock)

    response = await otp_view.validate_otp_endpoint(
        OTPValidateRequest(email="user@example.com", code="123456"),
        redis=AsyncMock(),
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert json.loads(response.body) == {
        "code": "OTP_INVALID",
        "message": "Invalid OTP code",
        "details": {"attempts_remaining": 2},
    }


@pytest.mark.asyncio
async def test_verify_returns_bad_request_for_expired_otp(monkeypatch):
    validate_mock = AsyncMock(side_effect=OTPExpiredError("OTP code has expired"))
    monkeypatch.setattr(otp_view.OTPService, "validate", validate_mock)

    response = await otp_view.validate_otp_endpoint(
        OTPValidateRequest(email="user@example.com", code="123456"),
        redis=AsyncMock(),
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert json.loads(response.body) == {
        "code": "OTP_EXPIRED",
        "message": "OTP code has expired",
        "details": {"attempts_remaining": None, "resend_available": True},
    }


@pytest.mark.asyncio
async def test_verify_returns_too_many_requests_for_locked_user(monkeypatch):
    validate_mock = AsyncMock(side_effect=OTPLockedError(300))
    monkeypatch.setattr(otp_view.OTPService, "validate", validate_mock)

    response = await otp_view.validate_otp_endpoint(
        OTPValidateRequest(email="user@example.com", code="123456"),
        redis=AsyncMock(),
    )

    assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    response_data = json.loads(response.body)
    assert response_data["code"] == "USER_BLOCKED"
    assert "blocked_until" in response_data["details"]


@pytest.mark.asyncio
async def test_send_returns_too_many_requests_for_locked_user(monkeypatch):
    generate_mock = AsyncMock(side_effect=OTPLockedError(300))
    monkeypatch.setattr(otp_view.OTPService, "generate", generate_mock)

    response = await otp_view.generate_otp_endpoint(
        OTPGenerateRequest(email="user@example.com"),
        redis=AsyncMock(),
    )

    assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    response_data = json.loads(response.body)
    assert response_data["code"] == "USER_BLOCKED"
    assert "blocked_until" in response_data["details"]


@pytest.mark.asyncio
async def test_generate_raises_locked_error_when_user_is_blocked(monkeypatch):
    service = otp_view.OTPService(redis=AsyncMock())
    monkeypatch.setattr(service.repo, "get_lock_ttl", AsyncMock(return_value=300))

    with pytest.raises(OTPLockedError) as exc_info:
        await service.generate("user@example.com")

    assert exc_info.value.seconds == 300


