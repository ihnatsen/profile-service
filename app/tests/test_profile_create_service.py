"""
Unit tests for ProfileService.

All external dependencies are mocked:
  - user_repository (DB layer)
  - AuthService (Cognito)
  - validate_and_save_address
  - hash_password
  - passport_exists / phone_exists
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

from fastapi import HTTPException

from app.profile.services.profile_create_service import ProfileService
from app.core.enums.profile_enums import ConsentType


# ──────────────────────────────────────────────
# Helpers / fixtures
# ──────────────────────────────────────────────

def _make_agreement(consent_type: str, version: str | None = None):
    ag = MagicMock()
    ag.type = consent_type
    ag.version = version
    return ag


def _make_profile_request(
    email: str = "test@example.com",
    phone: str = "+48123456789",
    agreements=None,
    addresses=None,
    personal_info=None,
    billing_same_as_registration: bool = False,
):
    req = MagicMock()
    contact = MagicMock()
    contact.email = email
    contact.phone = phone
    req.contact = contact
    req.agreements = agreements if agreements is not None else [
        _make_agreement("BANKING_AGREEMENT"),
    ]
    req.addresses = addresses or []
    req.personal_info = personal_info
    req.billing_same_as_registration = billing_same_as_registration
    return req


@pytest.fixture
def service():
    return ProfileService()


@pytest.fixture
def mock_db():
    return AsyncMock()


# ──────────────────────────────────────────────
# _prepare_consents – happy path
# ──────────────────────────────────────────────

def test_prepare_consents_banking_agreement(service):
    req = _make_profile_request(agreements=[_make_agreement("BANKING_AGREEMENT")])
    consents = service._prepare_consents(req)

    types = [c for c, _, __ in consents]
    assert ConsentType.BANKING_AGREEMENT in types


def test_prepare_consents_combined_privacy_and_terms(service):
    """Combined 'PRIVACY_POLICY_AND_TERMS_OF_USE' should produce two records."""
    req = _make_profile_request(
        agreements=[
            _make_agreement("BANKING_AGREEMENT"),
            _make_agreement("PRIVACY_POLICY_AND_TERMS_OF_USE", version="1.0"),
        ]
    )
    consents = service._prepare_consents(req)
    types = [c for c, _, __ in consents]

    assert ConsentType.PRIVACY_POLICY in types
    assert ConsentType.TERMS_AND_CONDITIONS in types


def test_prepare_consents_privacy_without_terms_adds_terms(service):
    """PRIVACY_POLICY alone should automatically add TERMS_AND_CONDITIONS."""
    req = _make_profile_request(
        agreements=[
            _make_agreement("BANKING_AGREEMENT"),
            _make_agreement("PRIVACY_POLICY"),
        ]
    )
    consents = service._prepare_consents(req)
    types = [c for c, _, __ in consents]

    assert ConsentType.TERMS_AND_CONDITIONS in types


def test_prepare_consents_invalid_type_raises_422(service):
    req = _make_profile_request(
        agreements=[
            _make_agreement("BANKING_AGREEMENT"),
            _make_agreement("INVALID_TYPE_XYZ"),
        ]
    )
    with pytest.raises(HTTPException) as exc_info:
        service._prepare_consents(req)

    assert exc_info.value.status_code == 422


def test_prepare_consents_missing_banking_agreement_raises_422(service):
    """Request without BANKING_AGREEMENT must raise 422."""
    req = _make_profile_request(
        agreements=[_make_agreement("PRIVACY_POLICY")]
    )
    with pytest.raises(HTTPException) as exc_info:
        service._prepare_consents(req)

    assert exc_info.value.status_code == 422
    detail = exc_info.value.detail
    assert "agreements" in detail["details"]


def test_prepare_consents_empty_agreements_raises_422(service):
    req = _make_profile_request(agreements=[])
    with pytest.raises(HTTPException) as exc_info:
        service._prepare_consents(req)
    assert exc_info.value.status_code == 422


def test_prepare_consents_consent_version_stored(service):
    req = _make_profile_request(
        agreements=[_make_agreement("BANKING_AGREEMENT", version="v2.1")]
    )
    consents = service._prepare_consents(req)
    versions = [v for _, __, v in consents]
    assert "v2.1" in versions


# ──────────────────────────────────────────────
# _prepare_addresses – happy path
# ──────────────────────────────────────────────


async def test_prepare_addresses_empty_list(service):
    req = _make_profile_request(addresses=[])
    result = await service._prepare_addresses(req)
    assert result == []



async def test_prepare_addresses_registration_only(service):
    addr = MagicMock()
    addr.type = "registration"
    addr.street = "Main St"
    addr.house_number = "1"
    addr.apartment = "1A"
    addr.country = "Poland"
    addr.postal_code = "00-001"
    addr.city = "Warsaw"

    req = _make_profile_request(addresses=[addr])

    with patch(
        "app.profile.services.profile_create_service.validate_and_save_address",
        new_callable=AsyncMock,
    ):
        result = await service._prepare_addresses(req)

    from app.core.enums.profile_enums import AddressType
    types = [a["address_type"] for a in result]
    assert AddressType.REGISTRATION in types



async def test_prepare_addresses_invalid_type_raises_422(service):
    addr = MagicMock()
    addr.type = "UNKNOWN_TYPE"
    addr.street = "Main St"
    addr.house_number = "1"
    addr.apartment = "1A"
    addr.country = "Poland"
    addr.postal_code = "00-001"
    addr.city = "Warsaw"

    req = _make_profile_request(addresses=[addr])

    with pytest.raises(HTTPException) as exc_info:
        await service._prepare_addresses(req)

    assert exc_info.value.status_code == 422



async def test_prepare_addresses_billing_same_as_registration(service):
    """When billing_same_as_registration=True, a billing copy should be added."""
    addr = MagicMock()
    addr.type = "registration"
    addr.street = "Main St"
    addr.house_number = "1"
    addr.apartment = "1A"
    addr.country = "Poland"
    addr.postal_code = "00-001"
    addr.city = "Warsaw"

    req = _make_profile_request(
        addresses=[addr],
        billing_same_as_registration=True,
    )

    with patch(
        "app.profile.services.profile_create_service.validate_and_save_address",
        new_callable=AsyncMock,
    ):
        result = await service._prepare_addresses(req)

    from app.core.enums.profile_enums import AddressType
    types = [a["address_type"] for a in result]
    assert AddressType.BILLING in types


# ──────────────────────────────────────────────
# create_temporary_profile – happy path
# ──────────────────────────────────────────────


async def test_create_temporary_profile_success(service, mock_db):
    req = _make_profile_request()

    fake_user = MagicMock()
    fake_user.id = "user-uuid-1234"

    with (
        patch(
            "app.profile.services.profile_create_service.user_repository.find_by_email",
            new_callable=AsyncMock,
            return_value=None,
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.create_user_with_temporary_password",
            new_callable=AsyncMock,
            return_value="TempPass123!",
        ),
        patch(
            "app.profile.services.profile_create_service.hash_password",
            new_callable=AsyncMock,
            return_value="hashed_password",
        ),
        patch(
            "app.profile.services.profile_create_service.passport_exists",
            new_callable=AsyncMock,
            return_value=False,
        ),
        patch(
            "app.profile.services.profile_create_service.phone_exists",
            new_callable=AsyncMock,
            return_value=False,
        ),
        patch(
            "app.profile.services.profile_create_service.user_repository.create_user_with_credentials",
            new_callable=AsyncMock,
            return_value=fake_user,
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.send_temporary_password_email",
            new_callable=AsyncMock,
        ),
        patch(
            "app.profile.services.profile_create_service.validate_and_save_address",
            new_callable=AsyncMock,
        ),
    ):
        response = await service.create_temporary_profile(req, mock_db)

    assert response.user_id == "user-uuid-1234"


# ──────────────────────────────────────────────
# create_temporary_profile – duplicate email
# ──────────────────────────────────────────────


async def test_create_temporary_profile_duplicate_email_raises_409(service, mock_db):
    req = _make_profile_request()

    existing_user = MagicMock()

    with patch(
        "app.profile.services.profile_create_service.user_repository.find_by_email",
        new_callable=AsyncMock,
        return_value=existing_user,
    ):
        with pytest.raises(HTTPException) as exc_info:
            await service.create_temporary_profile(req, mock_db)

    assert exc_info.value.status_code == 409
    assert "email" in exc_info.value.detail["details"]


# ──────────────────────────────────────────────
# create_temporary_profile – duplicate passport
# ──────────────────────────────────────────────


async def test_create_temporary_profile_duplicate_passport_raises_409(service, mock_db):
    pi = MagicMock()
    pi.passport_id = "ABC1234567"
    pi.first_name = "John"
    pi.last_name = "Doe"
    pi.middle_name = None
    pi.birth_date = None

    req = _make_profile_request(personal_info=pi)

    with (
        patch(
            "app.profile.services.profile_create_service.user_repository.find_by_email",
            new_callable=AsyncMock,
            return_value=None,
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.create_user_with_temporary_password",
            new_callable=AsyncMock,
            return_value="TempPass123!",
        ),
        patch(
            "app.profile.services.profile_create_service.hash_password",
            new_callable=AsyncMock,
            return_value="hashed",
        ),
        patch(
            "app.profile.services.profile_create_service.passport_exists",
            new_callable=AsyncMock,
            return_value=True,
        ),
        patch(
            "app.profile.services.profile_create_service.validate_and_save_address",
            new_callable=AsyncMock,
        ),
    ):
        with pytest.raises(HTTPException) as exc_info:
            await service.create_temporary_profile(req, mock_db)

    assert exc_info.value.status_code == 409
    assert "passportId" in exc_info.value.detail["details"]


# ──────────────────────────────────────────────
# create_temporary_profile – duplicate phone
# ──────────────────────────────────────────────


async def test_create_temporary_profile_duplicate_phone_raises_409(service, mock_db):
    req = _make_profile_request(phone="+48123456789")

    with (
        patch(
            "app.profile.services.profile_create_service.user_repository.find_by_email",
            new_callable=AsyncMock,
            return_value=None,
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.create_user_with_temporary_password",
            new_callable=AsyncMock,
            return_value="TempPass123!",
        ),
        patch(
            "app.profile.services.profile_create_service.hash_password",
            new_callable=AsyncMock,
            return_value="hashed",
        ),
        patch(
            "app.profile.services.profile_create_service.passport_exists",
            new_callable=AsyncMock,
            return_value=False,
        ),
        patch(
            "app.profile.services.profile_create_service.phone_exists",
            new_callable=AsyncMock,
            return_value=True,
        ),
        patch(
            "app.profile.services.profile_create_service.validate_and_save_address",
            new_callable=AsyncMock,
        ),
    ):
        with pytest.raises(HTTPException) as exc_info:
            await service.create_temporary_profile(req, mock_db)

    assert exc_info.value.status_code == 409
    assert "phone" in exc_info.value.detail["details"]


# ──────────────────────────────────────────────
# create_temporary_profile – email send fails → 500
# ──────────────────────────────────────────────


async def test_create_temporary_profile_email_send_failure_raises_500(service, mock_db):
    req = _make_profile_request()

    fake_user = MagicMock()
    fake_user.id = "user-uuid-5678"

    with (
        patch(
            "app.profile.services.profile_create_service.user_repository.find_by_email",
            new_callable=AsyncMock,
            return_value=None,
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.create_user_with_temporary_password",
            new_callable=AsyncMock,
            return_value="TempPass123!",
        ),
        patch(
            "app.profile.services.profile_create_service.hash_password",
            new_callable=AsyncMock,
            return_value="hashed",
        ),
        patch(
            "app.profile.services.profile_create_service.passport_exists",
            new_callable=AsyncMock,
            return_value=False,
        ),
        patch(
            "app.profile.services.profile_create_service.phone_exists",
            new_callable=AsyncMock,
            return_value=False,
        ),
        patch(
            "app.profile.services.profile_create_service.user_repository.create_user_with_credentials",
            new_callable=AsyncMock,
            return_value=fake_user,
        ),
        patch(
            "app.profile.services.profile_create_service.AuthService.send_temporary_password_email",
            new_callable=AsyncMock,
            side_effect=Exception("SMTP error"),
        ),
        patch(
            "app.profile.services.profile_create_service.validate_and_save_address",
            new_callable=AsyncMock,
        ),
    ):
        with pytest.raises(HTTPException) as exc_info:
            await service.create_temporary_profile(req, mock_db)

    assert exc_info.value.status_code == 500


# ──────────────────────────────────────────────
# get_user_by_email
# ──────────────────────────────────────────────


async def test_get_user_by_email_returns_none_when_not_found(service, mock_db):
    with patch(
        "app.profile.services.profile_create_service.user_repository.find_by_email",
        new_callable=AsyncMock,
        return_value=None,
    ):
        result = await service.get_user_by_email("notfound@example.com", mock_db)

    assert result is None



async def test_get_user_by_email_returns_user_profile_info(service, mock_db):
    fake_user = MagicMock()
    fake_user.email = "found@example.com"
    fake_user.profile_type.value = "temporary"
    fake_user.is_blocked = False

    with patch(
        "app.profile.services.profile_create_service.user_repository.find_by_email",
        new_callable=AsyncMock,
        return_value=fake_user,
    ):
        result = await service.get_user_by_email("found@example.com", mock_db)

    assert result is not None
    assert result.email == "found@example.com"
    assert result.type == "temporary"
    assert result.is_blocked is False



async def test_get_user_by_email_requires_db_session(service):
    with pytest.raises(AssertionError):
        await service.get_user_by_email("test@example.com", db=None)
