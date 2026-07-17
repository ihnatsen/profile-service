import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import jwt
import pytest

from app.api.helper.dependencies import CurrentUser
from app.core.config import settings
from app.otp.exceptions import OTPExpiredError, OTPInvalidError, OTPNotFoundError
from fastapi import HTTPException

from app.otp.schemas.request import (
    AccountClosureOTPGenerateRequest,
    AccountClosureOTPValidateRequest,
    OTPGenerateRequest,
    OTPValidateRequest,
)
from app.otp.services.otp_service import OTPService
from app.otp.views import otp_view
from app.otp.views.otp_view import generate_otp_endpoint, validate_otp_endpoint


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        OTPInvalidError("bad"),
        OTPExpiredError("old"),
        OTPNotFoundError("missing"),
    ],
)
async def test_account_closure_otp_failure_returns_401(monkeypatch, error):
    user_id = uuid4()
    account_id = uuid4()

    async def closure_context(**_kwargs):
        return (
            CurrentUser("user@example.com", "access", "cognito-sub"),
            SimpleNamespace(id=user_id),
            account_id,
            f"ACCOUNT_CLOSURE:{user_id}:{account_id}",
        )

    async def fail_validate(*_args, **_kwargs):
        raise error

    monkeypatch.setattr(otp_view, "get_account_closure_context", closure_context)
    monkeypatch.setattr(OTPService, "validate", fail_validate)
    response = await validate_otp_endpoint(
        AccountClosureOTPValidateRequest(
            accountId=account_id, purpose="ACCOUNT_CLOSURE", code="000000"
        ),
        redis=object(),
        authorization="Bearer access",
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_account_closure_otp_success_returns_bound_token(monkeypatch):
    user_id = uuid4()
    account_id = uuid4()
    secret = "test-secret-at-least-32-bytes-long!!"
    monkeypatch.setattr(settings, "account_closure_token_secret", secret)

    async def closure_context(**_kwargs):
        return (
            CurrentUser("user@example.com", "access", "cognito-sub"),
            SimpleNamespace(id=user_id),
            account_id,
            f"ACCOUNT_CLOSURE:{user_id}:{account_id}",
        )

    async def validate(*_args, **_kwargs):
        return True

    monkeypatch.setattr(otp_view, "get_account_closure_context", closure_context)
    monkeypatch.setattr(OTPService, "validate", validate)
    response = await validate_otp_endpoint(
        AccountClosureOTPValidateRequest(
            accountId=account_id, purpose="ACCOUNT_CLOSURE", code="123456"
        ),
        redis=object(),
        authorization="Bearer access",
    )
    body = json.loads(response.body)
    claims = jwt.decode(
        body["verificationToken"],
        secret,
        algorithms=["HS256"],
        audience=settings.account_closure_token_audience,
        issuer=settings.account_closure_token_issuer,
    )
    assert body["expiresIn"] == 300
    assert claims["sub"] == "cognito-sub"
    assert claims["user_id"] == str(user_id)
    assert claims["account_id"] == str(account_id)
    assert claims["purpose"] == "ACCOUNT_CLOSURE"


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", [generate_otp_endpoint, validate_otp_endpoint])
async def test_account_closure_otp_requires_bearer_auth(endpoint):
    account_id = uuid4()
    body = (
        AccountClosureOTPGenerateRequest(
            accountId=account_id, purpose="ACCOUNT_CLOSURE"
        )
        if endpoint is generate_otp_endpoint
        else AccountClosureOTPValidateRequest(
            accountId=account_id, purpose="ACCOUNT_CLOSURE", code="123456"
        )
    )

    with pytest.raises(HTTPException) as exc_info:
        await endpoint(body, redis=object(), authorization=None)

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
@pytest.mark.parametrize("authorization", [None, "Bearer invalid-token"])
async def test_generic_otp_send_ignores_auth_and_profile_dependencies(
    monkeypatch, authorization
):
    generate = AsyncMock(return_value="123456")

    async def unexpected_context(**_kwargs):
        raise AssertionError("generic OTP must not resolve Cognito or profile DB")

    monkeypatch.setattr(OTPService, "generate", generate)
    monkeypatch.setattr(otp_view, "get_account_closure_context", unexpected_context)

    response = await generate_otp_endpoint(
        OTPGenerateRequest(email="user@example.com"),
        redis=object(),
        authorization=authorization,
    )

    assert response.status_code == 200
    generate.assert_awaited_once_with("user@example.com", None)


@pytest.mark.asyncio
@pytest.mark.parametrize("authorization", [None, "Bearer invalid-token"])
async def test_generic_otp_verify_ignores_auth_and_profile_dependencies(
    monkeypatch, authorization
):
    validate = AsyncMock(return_value=True)

    async def unexpected_context(**_kwargs):
        raise AssertionError("generic OTP must not resolve Cognito or profile DB")

    monkeypatch.setattr(OTPService, "validate", validate)
    monkeypatch.setattr(otp_view, "get_account_closure_context", unexpected_context)

    response = await validate_otp_endpoint(
        OTPValidateRequest(email="user@example.com", code="123456"),
        redis=object(),
        authorization=authorization,
    )

    assert response.status_code == 200
    assert json.loads(response.body) == {"verified": True}
    validate.assert_awaited_once_with("user@example.com", "123456")
