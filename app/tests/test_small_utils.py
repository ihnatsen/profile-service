"""
Unit tests for small utility modules:
- user_response_schema
- card_service
- password_validator
- reset_link
- contact_enum
- auth exceptions
- auth schemas
"""

import pytest
from unittest.mock import patch
from fastapi import HTTPException

from app.api.services.card_service import CardService
from app.api.schemas.user_response_schema import AddressResponse, AddressSubmitResponse
from app.auth.helpers.password_validator import validate_password
from app.auth.helpers.reset_link import build_reset_link
from app.core.enums.contact_enum import ErrorCode
from app.auth.exceptions import CognitoError
from app.auth.schemas.base import UserProfileInfo
from app.api.user.validators import validate_password as api_validate_password, PasswordValidationError


def test_card_service_get_cards_returns_empty_list():
    """Should return an empty list when no cards are configured."""
    result = CardService.get_cards()
    assert result == []


def test_card_service_get_cards_is_static():
    """Should return the same result on repeated calls."""
    result1 = CardService.get_cards()
    result2 = CardService.get_cards()
    assert result1 == result2


def test_address_response_with_none():
    """Should allow address to be None."""
    obj = AddressResponse(address=None)
    assert obj.address is None


def test_address_submit_response():
    """Should store the status string correctly."""
    obj = AddressSubmitResponse(status="ok")
    assert obj.status == "ok"


def test_password_validator_valid_password():
    """Should not raise for a password that meets all requirements."""
    validate_password("ValidPass1!")


def test_password_validator_invalid_raises_400():
    """Should raise HTTP 400 with VALIDATION_ERROR code for a weak password."""
    with pytest.raises(HTTPException) as exc_info:
        validate_password("weak")
    assert exc_info.value.status_code == 400
    assert exc_info.value.detail["code"] == "VALIDATION_ERROR"


def test_password_validator_empty_raises_400():
    """Should raise HTTP 400 for an empty password string."""
    with pytest.raises(HTTPException) as exc_info:
        validate_password("")
    assert exc_info.value.status_code == 400


def test_build_reset_link_contains_token():
    """Should include the token in the generated reset link."""
    with patch("app.auth.helpers.reset_link.settings") as mock_settings:
        mock_settings.accounts_url = "https://example.com/"
        result = build_reset_link("abc123")
    assert "abc123" in result
    assert result.startswith("https://example.com/")


def test_build_reset_link_format():
    """Should produce a correctly formatted reset URL with the token as a query param."""
    with patch("app.auth.helpers.reset_link.settings") as mock_settings:
        mock_settings.accounts_url = "https://app.example.com/"
        result = build_reset_link("token-xyz")
    assert result == "https://app.example.com/login?token=token-xyz"


def test_error_code_values():
    """Should expose the correct string values for each ErrorCode member."""
    assert ErrorCode.ROW_ALREADY_EXISTS == "ROW_ALREADY_EXISTS"
    assert ErrorCode.INVALID_EMAIL == "INVALID_EMAIL"
    assert ErrorCode.INVALID_PHONE == "INVALID_PHONE"
    assert ErrorCode.VALIDATION_ERROR == "VALIDATION_ERROR"


def test_error_code_is_str():
    """Should be a str subtype so it can be used directly as a string."""
    assert isinstance(ErrorCode.INVALID_EMAIL, str)


def test_cognito_error_has_code_and_message():
    """Should store both code and message on a CognitoError instance."""
    err = CognitoError("RESET_FAILED", "Something went wrong")
    assert err.code == "RESET_FAILED"
    assert err.message == "Something went wrong"


def test_cognito_error_is_exception():
    """Should be a subclass of Exception."""
    err = CognitoError("CODE", "msg")
    assert isinstance(err, Exception)


def test_user_profile_info_fields():
    """Should correctly store email, type, and is_blocked fields."""
    obj = UserProfileInfo(email="user@example.com", type="FULL", is_blocked=False)
    assert obj.email == "user@example.com"
    assert obj.type == "FULL"
    assert obj.is_blocked is False


def test_user_profile_info_blocked():
    """Should correctly reflect is_blocked=True for a blocked user."""
    obj = UserProfileInfo(email="blocked@example.com", type="TEMPORARY", is_blocked=True)
    assert obj.is_blocked is True


def test_api_validate_password_valid():
    """Should not raise for a password that meets all API-level requirements."""
    api_validate_password("ValidPass1!")


def test_api_validate_password_invalid_raises():
    """Should raise PasswordValidationError for a password that fails validation."""
    with pytest.raises(PasswordValidationError):
        api_validate_password("weak")


def test_password_validation_error_has_errors():
    """Should store all provided error messages on the PasswordValidationError."""
    err = PasswordValidationError(["too short", "no uppercase"])
    assert len(err.errors) == 2
    assert "too short" in err.errors