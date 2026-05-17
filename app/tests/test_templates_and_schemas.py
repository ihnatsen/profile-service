"""
Unit tests for email templates, EmailService, and profile agreement request schemas.
"""

import pytest
from unittest.mock import MagicMock, patch
from botocore.exceptions import ClientError


# ════════════════════════════════════════════════
# email_template.py
# ════════════════════════════════════════════════

from app.templates.email_template import (
    otp_email_template,
    temporary_password_template,
    password_reset_link_template,
)


# ── otp_email_template ─────────────────────────

def test_otp_email_template_contains_otp():
    subject, text, html = otp_email_template("123456")
    assert "123456" in text
    assert "123456" in html


def test_otp_email_template_returns_three_values():
    result = otp_email_template("000000")
    assert len(result) == 3
    subject, text, html = result
    assert isinstance(subject, str)
    assert isinstance(text, str)
    assert isinstance(html, str)


def test_otp_email_template_subject_not_empty():
    subject, _, _ = otp_email_template("123456")
    assert len(subject) > 0


# ── temporary_password_template ────────────────

async def test_temporary_password_template_contains_password():
    subject, text, html = await temporary_password_template("2025-01-01 12:00 UTC", "TempPass1!")
    assert "TempPass1!" in text
    assert "TempPass1!" in html


async def test_temporary_password_template_escapes_html_chars():
    subject, text, html = await temporary_password_template("2025-01-01", "Pass<>&\"!")
    # HTML should escape < > & characters
    assert "<" not in html.split("temporary password is:")[1].split("Expires")[0] or "Pass&lt;" in html or "Pass<" not in html


async def test_temporary_password_template_contains_date():
    subject, text, html = await temporary_password_template("2099-12-31 23:59 UTC", "Pass1!")
    assert "2099-12-31 23:59 UTC" in text


async def test_temporary_password_template_returns_three_values():
    result = await temporary_password_template("2025-01-01", "Pass1!")
    assert len(result) == 3


# ── password_reset_link_template ───────────────

def test_password_reset_link_template_contains_link():
    reset_link = "https://example.com/reset?token=abc123"

    # Mock the html file reading
    with patch("app.templates.email_template.Path.read_text", return_value="Click here: {{ reset_link }}"):
        subject, text, html = password_reset_link_template(reset_link)

    assert reset_link in text
    assert reset_link in html


def test_password_reset_link_template_subject_not_empty():
    with patch("app.templates.email_template.Path.read_text", return_value="{{ reset_link }}"):
        subject, _, _ = password_reset_link_template("https://example.com/reset")
    assert len(subject) > 0


def test_password_reset_link_template_replaces_placeholder():
    with patch("app.templates.email_template.Path.read_text", return_value="Reset: {{ reset_link }} here"):
        _, _, html = password_reset_link_template("https://example.com/reset?token=xyz")
    assert "{{ reset_link }}" not in html
    assert "https://example.com/reset?token=xyz" in html


# ════════════════════════════════════════════════
# otp email_service (EmailService)
# ════════════════════════════════════════════════

from app.otp.services.email_service import EmailService


def _make_ses_client(side_effect=None, return_value=None):
    client = MagicMock()
    if side_effect:
        client.send_email = MagicMock(side_effect=side_effect)
    else:
        client.send_email = MagicMock(return_value=return_value or {"MessageId": "msg-001"})
    return client


def test_email_service_send_email_success():
    svc = EmailService.__new__(EmailService)
    svc.client = _make_ses_client(return_value={"MessageId": "msg-001"})

    with patch("app.core.config.settings") as mock_settings:
        mock_settings.default_email_from = "noreply@example.com"
        result = svc.send_email(
            to="user@example.com",
            subject="Test",
            text="Hello",
            html="<p>Hello</p>",
        )

    assert result["MessageId"] == "msg-001"


def test_email_service_send_email_without_html():
    svc = EmailService.__new__(EmailService)
    svc.client = _make_ses_client(return_value={"MessageId": "msg-002"})

    with patch("app.core.config.settings") as mock_settings:
        mock_settings.default_email_from = "noreply@example.com"
        result = svc.send_email(
            to="user@example.com",
            subject="Test",
            text="Hello",
            html=None,
        )

    assert result is not None
    call_kwargs = svc.client.send_email.call_args[1]
    assert "Html" not in call_kwargs["Message"]["Body"]


def test_email_service_send_email_raises_client_error():
    svc = EmailService.__new__(EmailService)
    error = ClientError({"Error": {"Code": "SESError", "Message": "SES failed"}}, "SendEmail")
    svc.client = _make_ses_client(side_effect=error)

    with patch("app.core.config.settings") as mock_settings:
        mock_settings.default_email_from = "noreply@example.com"
        with pytest.raises(ClientError):
            svc.send_email("user@example.com", "Subject", "text")


def test_email_service_send_email_raises_unexpected_error():
    svc = EmailService.__new__(EmailService)
    svc.client = _make_ses_client(side_effect=Exception("unexpected"))

    with patch("app.core.config.settings") as mock_settings:
        mock_settings.default_email_from = "noreply@example.com"
        with pytest.raises(Exception):
            svc.send_email("user@example.com", "Subject", "text")


# ════════════════════════════════════════════════
# profile_agreement request schemas
# ════════════════════════════════════════════════

from app.profile.schemas.profile_agreement.request import (
    ConsentRequest,
    PersonalInfo,
    RawContact,
    Address,
    CreateProfileRequest,
)


def _make_personal_info(**kwargs):
    defaults = {
        "firstName": "John",
        "lastName": "Doe",
        "passportId": "ABC1234567",
        "birthDate": "01\\01\\1990",
    }
    defaults.update(kwargs)
    return defaults


def _make_contact_info(**kwargs):
    defaults = {
        "email": "user@example.com",
        "phone": "+48123456789",
    }
    defaults.update(kwargs)
    return defaults


# ── PersonalInfo ───────────────────────────────

def test_personal_info_valid():
    data = _make_personal_info()
    obj = PersonalInfo.model_validate(data)
    assert obj.first_name == "John"
    assert obj.last_name == "Doe"


def test_personal_info_invalid_first_name_raises():
    from pydantic import ValidationError
    data = _make_personal_info(firstName="J1")
    with pytest.raises(ValidationError):
        PersonalInfo.model_validate(data)


def test_personal_info_invalid_passport_raises():
    from pydantic import ValidationError
    data = _make_personal_info(passportId="bad")
    with pytest.raises(ValidationError):
        PersonalInfo.model_validate(data)


def test_personal_info_optional_middle_name():
    data = _make_personal_info(middleName="Michael")
    obj = PersonalInfo.model_validate(data)
    assert obj.middle_name == "Michael"


# ── RawContact ─────────────────────────────────

def test_contact_info_valid():
    data = _make_contact_info()
    obj = RawContact.model_validate(data)
    assert obj.email == "user@example.com"


def test_contact_info_invalid_email_raises():
    from pydantic import ValidationError
    data = _make_contact_info(email="not-an-email")
    with pytest.raises(ValidationError):
        RawContact.model_validate(data)


def test_contact_info_invalid_phone_raises():
    from pydantic import ValidationError
    data = _make_contact_info(phone="12345")
    with pytest.raises(ValidationError):
        RawContact.model_validate(data)