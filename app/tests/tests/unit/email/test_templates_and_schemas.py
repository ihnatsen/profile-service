"""
Unit tests for email templates, EmailService, and profile agreement request schemas.
"""

from datetime import date, timedelta
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError
from pydantic import ValidationError

from app.otp.services.email_service import EmailService
from app.profile.schemas.profile_agreement.request import PersonalInfo, RawContact
from app.templates.email_template import (
    otp_email_template,
    password_reset_link_template,
    temporary_password_template,
)


def _make_ses_client(side_effect=None, return_value=None):
    """Build a mocked SES client with a configured send_email method."""
    client = MagicMock()
    if side_effect:
        client.send_email = MagicMock(side_effect=side_effect)
    else:
        client.send_email = MagicMock(
            return_value=return_value or {"MessageId": "msg-001"}
        )
    return client


def _make_personal_info(**kwargs):
    """Build a valid PersonalInfo payload dict, overriding fields as needed."""
    defaults = {
        "firstName": "John",
        "lastName": "Doe",
        "passportId": "ABC1234567",
        "birthDate": "01\\01\\1990",
    }
    defaults.update(kwargs)
    return defaults


def _make_contact_info(**kwargs):
    """Build a valid RawContact payload dict, overriding fields as needed."""
    defaults = {
        "email": "user@example.com",
        "phone": "+48123456789",
    }
    defaults.update(kwargs)
    return defaults


def _subtract_years(source: date, years: int) -> date:
    try:
        return source.replace(year=source.year - years)
    except ValueError:
        return source.replace(month=2, day=28, year=source.year - years)


def _format_birth_date(value: date) -> str:
    return value.strftime(r"%d\%m\%Y")


def test_otp_email_template_contains_otp():
    """Should include the OTP code in both the plain-text and HTML body."""
    subject, text, html = otp_email_template("123456")
    assert "123456" in text
    assert "123456" in html


def test_otp_email_template_returns_three_values():
    """Should return a 3-tuple of strings: (subject, text, html)."""
    result = otp_email_template("000000")
    assert len(result) == 3
    subject, text, html = result
    assert isinstance(subject, str)
    assert isinstance(text, str)
    assert isinstance(html, str)


def test_otp_email_template_subject_not_empty():
    """Should produce a non-empty subject line."""
    subject, _, _ = otp_email_template("123456")
    assert len(subject) > 0


async def test_temporary_password_template_contains_password():
    """Should include the temporary password in both plain-text and HTML bodies."""
    subject, text, html = await temporary_password_template(
        "2025-01-01 12:00 UTC", "TempPass1!"
    )
    assert "TempPass1!" in text
    assert "TempPass1!" in html


async def test_temporary_password_template_escapes_html_chars():
    """Should safely handle passwords containing HTML special characters."""
    subject, text, html = await temporary_password_template("2025-01-01", 'Pass<>&"!')
    assert (
        "<" not in html.split("temporary password is:")[1].split("Expires")[0]
        or "Pass&lt;" in html
        or "Pass<" not in html
    )


async def test_temporary_password_template_contains_date():
    """Should include the expiry date string in the plain-text body."""
    subject, text, html = await temporary_password_template(
        "2099-12-31 23:59 UTC", "Pass1!"
    )
    assert "2099-12-31 23:59 UTC" in text


async def test_temporary_password_template_returns_three_values():
    """Should return a 3-tuple of strings: (subject, text, html)."""
    result = await temporary_password_template("2025-01-01", "Pass1!")
    assert len(result) == 3


def test_password_reset_link_template_contains_link():
    """Should include the full reset link in both plain-text and HTML bodies."""
    reset_link = "https://example.com/reset?token=abc123"
    with patch(
        "app.templates.email_template.Path.read_text",
        return_value="Click here: {{ reset_link }}",
    ):
        subject, text, html = password_reset_link_template(reset_link)
    assert reset_link in text
    assert reset_link in html


def test_password_reset_link_template_subject_not_empty():
    """Should produce a non-empty subject line."""
    with patch(
        "app.templates.email_template.Path.read_text", return_value="{{ reset_link }}"
    ):
        subject, _, _ = password_reset_link_template("https://example.com/reset")
    assert len(subject) > 0


def test_password_reset_link_template_replaces_placeholder():
    """Should replace the {{ reset_link }} placeholder with the actual URL."""
    with patch(
        "app.templates.email_template.Path.read_text",
        return_value="Reset: {{ reset_link }} here",
    ):
        _, _, html = password_reset_link_template("https://example.com/reset?token=xyz")
    assert "{{ reset_link }}" not in html
    assert "https://example.com/reset?token=xyz" in html


def test_email_service_send_email_success():
    """Should return the SES response dict on a successful send."""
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
    """Should omit the Html body part when html is None."""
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
    """Should propagate a ClientError raised by the SES client."""
    svc = EmailService.__new__(EmailService)
    error = ClientError(
        {"Error": {"Code": "SESError", "Message": "SES failed"}}, "SendEmail"
    )
    svc.client = _make_ses_client(side_effect=error)

    with patch("app.core.config.settings") as mock_settings:
        mock_settings.default_email_from = "noreply@example.com"
        with pytest.raises(ClientError):
            svc.send_email("user@example.com", "Subject", "text")


def test_email_service_send_email_raises_unexpected_error():
    """Should propagate any unexpected exception raised during send."""
    svc = EmailService.__new__(EmailService)
    svc.client = _make_ses_client(side_effect=Exception("unexpected"))

    with patch("app.core.config.settings") as mock_settings:
        mock_settings.default_email_from = "noreply@example.com"
        with pytest.raises(Exception):
            svc.send_email("user@example.com", "Subject", "text")


def test_personal_info_valid():
    """Should parse a valid PersonalInfo payload into the correct fields."""
    data = _make_personal_info()
    obj = PersonalInfo.model_validate(data)
    assert obj.first_name == "John"
    assert obj.last_name == "Doe"


def test_personal_info_invalid_first_name_raises():
    """Should raise ValidationError when first_name contains digits."""
    from pydantic import ValidationError

    data = _make_personal_info(firstName="J1")
    with pytest.raises(ValidationError):
        PersonalInfo.model_validate(data)


def test_personal_info_invalid_passport_raises():
    """Should raise ValidationError for a malformed passport ID."""
    from pydantic import ValidationError

    data = _make_personal_info(passportId="bad")
    with pytest.raises(ValidationError):
        PersonalInfo.model_validate(data)


def test_personal_info_optional_middle_name():
    """Should correctly store an optional middle name when provided."""
    data = _make_personal_info(middleName="Michael")
    obj = PersonalInfo.model_validate(data)
    assert obj.middle_name == "Michael"


def test_personal_info_rejects_underage_birth_date():
    """Should reject a visitor who has not yet turned 18."""
    today = date.today()
    underage_birth_date = _subtract_years(today, 18) + timedelta(days=1)
    data = _make_personal_info(birthDate=_format_birth_date(underage_birth_date))

    with pytest.raises(ValidationError) as exc_info:
        PersonalInfo.model_validate(data)

    assert "Registration is available only for users aged 18 and older" in str(
        exc_info.value
    )


def test_contact_info_valid():
    """Should parse a valid RawContact payload into the correct email field."""
    data = _make_contact_info()
    obj = RawContact.model_validate(data)
    assert obj.email == "user@example.com"


def test_contact_info_invalid_email_raises():
    """Should raise ValidationError for a malformed email address."""
    from pydantic import ValidationError

    data = _make_contact_info(email="not-an-email")
    with pytest.raises(ValidationError):
        RawContact.model_validate(data)


def test_contact_info_invalid_phone_raises():
    """Should raise ValidationError for a phone number that fails format checks."""
    from pydantic import ValidationError

    data = _make_contact_info(phone="12345")
    with pytest.raises(ValidationError):
        RawContact.model_validate(data)


