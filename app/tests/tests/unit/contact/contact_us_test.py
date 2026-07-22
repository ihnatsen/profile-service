from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from app.api.endpoints import contact_us as contact_us_endpoint
from app.contact_us.schemas import CreateInquiryRequest


@pytest.mark.asyncio
async def test_get_contact_us_info_success():
    result = await contact_us_endpoint.get_contact_us_info()

    assert result.email == "hello@pretty.com"
    assert result.phone == "800 802 802"
    assert "monday_friday" in result.workingHours
    assert result.phoneTelUrl.startswith("tel:")
    assert result.emailMailtoUrl == "mailto:hello@pretty.com"
    assert "google.com/maps" in result.googleMapsUrl


@pytest.mark.asyncio
async def test_submit_inquiry_success(monkeypatch):
    db = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()

    inquiry = AsyncMock()
    inquiry.user_email = "john@example.com"
    inquiry.user_id = None
    inquiry.user_name = "John Doe"
    inquiry.subject = "Subject"
    inquiry.message = "Message"
    inquiry.created_at = None
    inquiry.marketing_consent = True

    create_inquiry_mock = AsyncMock(return_value=inquiry)
    send_confirmation_mock = AsyncMock()
    send_team_notification_mock = AsyncMock()

    monkeypatch.setattr(
        contact_us_endpoint.contact_us_service, "create_inquiry", create_inquiry_mock
    )
    monkeypatch.setattr(
        contact_us_endpoint.contact_us_service,
        "send_confirmation_email",
        send_confirmation_mock,
    )
    monkeypatch.setattr(
        contact_us_endpoint.contact_us_service,
        "send_team_notification_email",
        send_team_notification_mock,
    )

    payload = CreateInquiryRequest(
        yourName=" John Doe ",
        email="john@example.com",
        subject=" Subject ",
        message=" Message ",
        marketingConsent=True,
    )

    result = await contact_us_endpoint.submit_inquiry(payload=payload, db=db)

    assert result.message == "Message sent"
    assert "within 24 hours" in result.subtext

    create_inquiry_mock.assert_awaited_once()
    send_team_notification_mock.assert_awaited_once()
    send_confirmation_mock.assert_awaited_once_with(to="john@example.com")
    db.commit.assert_awaited_once()
    db.refresh.assert_awaited_once_with(inquiry)


def test_create_inquiry_request_rejects_whitespace_only_name():
    with pytest.raises(ValidationError):
        CreateInquiryRequest(
            yourName="   ",
            email="a@b.co",
            subject="x",
            message="y",
        )


def test_create_inquiry_request_rejects_name_shorter_than_2():
    with pytest.raises(ValidationError):
        CreateInquiryRequest(
            yourName="J",
            email="john@example.com",
            subject="x",
            message="y",
        )


def test_create_inquiry_request_rejects_name_longer_than_30():
    with pytest.raises(ValidationError):
        CreateInquiryRequest(
            yourName="x" * 31,
            email="john@example.com",
            subject="x",
            message="y",
        )


def test_create_inquiry_request_lowercases_email():
    payload = CreateInquiryRequest(
        yourName="John",
        email="John.Doe@Example.COM",
        subject="Hello",
        message="Message",
    )

    assert str(payload.email) == "john.doe@example.com"


def test_create_inquiry_request_normalizes_name_to_title_case():
    payload = CreateInquiryRequest(
        yourName=" tOnY   sOpRaNo ",
        email="john@example.com",
        subject="hello",
        message="message",
    )

    assert payload.yourName == "Tony Soprano"


def test_create_inquiry_request_normalizes_subject_and_message_sentence_case():
    payload = CreateInquiryRequest(
        yourName="John",
        email="john@example.com",
        subject=" hELLo wORLd. hOW are You? ",
        message=" first sentence. second sentence! third sentence? ",
    )

    assert payload.subject == "Hello world. How are you?"
    assert payload.message == "First sentence. Second sentence! Third sentence?"


def test_create_inquiry_request_rejects_email_shorter_than_6():
    with pytest.raises(ValidationError):
        CreateInquiryRequest(
            yourName="John",
            email="a@b.c",
            subject="Hello",
            message="Message",
        )


def test_create_inquiry_request_rejects_email_longer_than_55():
    long_local = "a" * 45
    with pytest.raises(ValidationError):
        CreateInquiryRequest(
            yourName="John",
            email=f"{long_local}@example.com",
            subject="Hello",
            message="Message",
        )


def test_create_inquiry_request_rejects_cyrillic_email():
    with pytest.raises(ValidationError):
        CreateInquiryRequest(
            yourName="John",
            email="тест@example.com",
            subject="Hello",
            message="Message",
        )


def test_create_inquiry_request_accepts_subject_up_to_150():
    payload = CreateInquiryRequest(
        yourName="John",
        email="a@b.co",
        subject="x" * 150,
        message="Valid message",
    )

    assert len(payload.subject) == 150


def test_create_inquiry_request_rejects_subject_longer_than_150():
    with pytest.raises(ValidationError):
        CreateInquiryRequest(
            yourName="John",
            email="a@b.co",
            subject="x" * 151,
            message="y",
        )


def test_create_inquiry_request_accepts_message_up_to_2000():
    payload = CreateInquiryRequest(
        yourName="John",
        email="a@b.co",
        subject="Valid",
        message="x" * 2000,
    )

    assert len(payload.message) == 2000


def test_create_inquiry_request_rejects_message_longer_than_2000():
    with pytest.raises(ValidationError):
        CreateInquiryRequest(
            yourName="John",
            email="a@b.co",
            subject="Valid",
            message="x" * 2001,
        )
