import os
import asyncio

import pytest

os.environ["DEBUG"] = "true"

from app.infrastructure.aws import email_service as email_module


def test_async_send_email_calls_ses_when_debug_true_but_skip_disabled(monkeypatch):
    called = {"value": False}

    def fake_send_email(to: str, subject: str, text: str, html: str | None = None):
        called["value"] = True
        return {"MessageId": "ses-123"}

    monkeypatch.setattr(email_module.settings, "debug", True)
    monkeypatch.setattr(email_module.settings, "email_skip_send", False)
    monkeypatch.setattr(email_module.email_service, "send_email", fake_send_email)

    result = asyncio.run(
        email_module.email_service.async_send_email(
            to="user@example.com",
            subject="Test subject",
            text="Test body",
        )
    )

    assert called["value"] is True
    assert result == {"MessageId": "ses-123"}


def test_async_send_email_skips_only_when_explicit_flag_enabled(monkeypatch):
    called = {"value": False}

    def fake_send_email(to: str, subject: str, text: str, html: str | None = None):
        called["value"] = True
        return {"MessageId": "ses-123"}

    monkeypatch.setattr(email_module.settings, "debug", False)
    monkeypatch.setattr(email_module.settings, "email_skip_send", True)
    monkeypatch.setattr(email_module.email_service, "send_email", fake_send_email)

    result = asyncio.run(
        email_module.email_service.async_send_email(
            to="user@example.com",
            subject="Test subject",
            text="Test body",
        )
    )

    assert called["value"] is False
    assert result["MessageId"].startswith("dev-")
