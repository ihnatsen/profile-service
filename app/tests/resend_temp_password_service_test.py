from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.api.services import resend_temp_password_service as service_module


@pytest.mark.asyncio
async def test_resend_temporary_password_updates_cognito_password(monkeypatch):
    email = "user@example.com"
    new_password = "NewPass1!"
    user = SimpleNamespace(id=uuid4())
    calls = []

    cache = SimpleNamespace(
        attempts=AsyncMock(return_value={"hour": 0, "day": 0}),
        get_cooldown=AsyncMock(return_value=0),
        add_attempt=AsyncMock(),
    )
    user_repository = SimpleNamespace(
        get_by_email=AsyncMock(return_value=user),
        update_temporary_password=AsyncMock(),
    )

    async def generate_password():
        return new_password

    async def set_temporary_password(user_email: str, password: str):
        calls.append("set_temporary_password")
        assert user_email == email
        assert password == new_password

    async def send_email(user_email: str, password: str):
        calls.append("send_email")
        assert user_email == email
        assert password == new_password

    async def hash_password(password: str):
        assert password == new_password
        return "hashed-password"

    monkeypatch.setattr(service_module, "generate_auth_password", generate_password)
    monkeypatch.setattr(service_module, "hash_password", hash_password)
    monkeypatch.setattr(
        service_module.AuthService,
        "set_temporary_password",
        set_temporary_password,
    )
    monkeypatch.setattr(
        service_module.AuthService,
        "send_temporary_password_email",
        send_email,
    )

    service = service_module.ResendTemporaryPasswordService(cache, user_repository)

    result = await service.resend_temporary_password(email=email)

    assert result is True
    assert calls == ["set_temporary_password", "send_email"]
    user_repository.update_temporary_password.assert_awaited_once()
    _, kwargs = user_repository.update_temporary_password.await_args
    assert kwargs["user_id"] == user.id
    assert kwargs["hashed_password"] == "hashed-password"
    cache.add_attempt.assert_awaited_once_with(email)


@pytest.mark.asyncio
async def test_resend_temporary_password_handles_unexpected_cognito_error(
    monkeypatch,
):
    email = "user@example.com"
    new_password = "NewPass1!"
    user = SimpleNamespace(id=uuid4())

    cache = SimpleNamespace(
        attempts=AsyncMock(return_value={"hour": 0, "day": 0}),
        get_cooldown=AsyncMock(return_value=0),
        add_attempt=AsyncMock(),
    )
    user_repository = SimpleNamespace(
        get_by_email=AsyncMock(return_value=user),
        update_temporary_password=AsyncMock(),
    )

    async def generate_password():
        return new_password

    async def set_temporary_password(_user_email: str, _password: str):
        raise ValueError("Unexpected Cognito error")

    monkeypatch.setattr(service_module, "generate_auth_password", generate_password)
    monkeypatch.setattr(
        service_module.AuthService,
        "set_temporary_password",
        set_temporary_password,
    )

    service = service_module.ResendTemporaryPasswordService(cache, user_repository)

    with pytest.raises(service_module.InternalServerError):
        await service.resend_temporary_password(email=email)

    user_repository.update_temporary_password.assert_not_awaited()
    cache.add_attempt.assert_not_awaited()
