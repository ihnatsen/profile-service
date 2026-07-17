from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.notifications.schemas import AccountClosureRequestedNotification
from app.notifications.service import account_closure_notification_service


@pytest.mark.asyncio
async def test_account_closure_notification_uses_profile_email(monkeypatch):
    calls = []

    async def find_user(*_args):
        return SimpleNamespace(email="owner@example.com")

    async def send(**kwargs):
        calls.append(kwargs)

    monkeypatch.setattr(
        "app.notifications.service.user_repository.find_by_id", find_user
    )
    monkeypatch.setattr(
        "app.notifications.service.email_service.async_send_email", send
    )
    now = datetime.now(UTC)
    payload = AccountClosureRequestedNotification(
        eventId=uuid4(),
        closureRequestId=uuid4(),
        accountId=uuid4(),
        userId=uuid4(),
        requestedAt=now,
        expiresAt=now + timedelta(hours=48),
    )
    await account_closure_notification_service.send_account_closure_requested_notification(
        object(), payload
    )
    assert calls[0]["to"] == "owner@example.com"
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_email_failure_propagates_for_outbox_retry(monkeypatch):
    async def find_user(*_args):
        return SimpleNamespace(email="owner@example.com")

    async def fail_send(**_kwargs):
        raise RuntimeError("SES unavailable")

    monkeypatch.setattr(
        "app.notifications.service.user_repository.find_by_id", find_user
    )
    monkeypatch.setattr(
        "app.notifications.service.email_service.async_send_email", fail_send
    )
    now = datetime.now(UTC)
    payload = AccountClosureRequestedNotification(
        eventId=uuid4(),
        closureRequestId=uuid4(),
        accountId=uuid4(),
        userId=uuid4(),
        requestedAt=now,
        expiresAt=now + timedelta(hours=48),
    )
    with pytest.raises(RuntimeError, match="SES unavailable"):
        await account_closure_notification_service.send_account_closure_requested_notification(
            object(), payload
        )


def test_account_closure_notification_endpoint_requires_admin_key(monkeypatch):
    monkeypatch.setattr(settings, "admin_api_secret", "internal-secret")

    async def send(*_args):
        return None

    monkeypatch.setattr(
        account_closure_notification_service,
        "send_account_closure_requested_notification",
        send,
    )
    now = datetime.now(UTC)
    payload = {
        "eventId": str(uuid4()),
        "closureRequestId": str(uuid4()),
        "accountId": str(uuid4()),
        "userId": str(uuid4()),
        "requestedAt": now.isoformat(),
        "expiresAt": (now + timedelta(hours=48)).isoformat(),
    }
    client = TestClient(app)
    assert (
        client.post(
            "/notifications/account-closure-requested", json=payload
        ).status_code
        == 401
    )
    response = client.post(
        "/notifications/account-closure-requested",
        json=payload,
        headers={"X-Admin-Api-Key": "internal-secret"},
    )
    assert response.status_code == 202
