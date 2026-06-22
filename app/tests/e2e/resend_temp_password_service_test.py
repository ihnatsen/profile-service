from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.services.api import resend_temp_password_service as service_module


@pytest.mark.asyncio
async def test_resend_temporary_password_delegates_to_delivery(monkeypatch):
    email = "user@example.com"
    user = SimpleNamespace(id=uuid4())
    db = object()

    cache = SimpleNamespace(
        attempts=AsyncMock(return_value={"hour": 0, "day": 0}),
        get_cooldown=AsyncMock(return_value=0),
        add_attempt=AsyncMock(),
    )
    user_repository = SimpleNamespace(
        get_by_email=AsyncMock(return_value=user),
        db=db,
    )

    deliver = AsyncMock()

    monkeypatch.setattr(service_module, "deliver_new_temporary_password", deliver)

    service = service_module.ResendTemporaryPasswordService(cache, user_repository)

    result = await service.resend_temporary_password(email=email)

    assert result is True
    deliver.assert_awaited_once_with(db, email=email, user_id=user.id)
    cache.add_attempt.assert_awaited_once_with(email)


@pytest.mark.asyncio
async def test_resend_temporary_password_handles_unexpected_delivery_error(
    monkeypatch,
):
    email = "user@example.com"
    user = SimpleNamespace(id=uuid4())

    cache = SimpleNamespace(
        attempts=AsyncMock(return_value={"hour": 0, "day": 0}),
        get_cooldown=AsyncMock(return_value=0),
        add_attempt=AsyncMock(),
    )
    user_repository = SimpleNamespace(
        get_by_email=AsyncMock(return_value=user),
        db=object(),
    )

    async def deliver(*_args, **_kwargs):
        raise ValueError("Unexpected delivery error")

    monkeypatch.setattr(service_module, "deliver_new_temporary_password", deliver)

    service = service_module.ResendTemporaryPasswordService(cache, user_repository)

    with pytest.raises(service_module.InternalServerError):
        await service.resend_temporary_password(email=email)

    cache.add_attempt.assert_not_awaited()
