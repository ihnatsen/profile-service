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
from unittest.mock import patch, MagicMock
from fastapi import HTTPException


# ════════════════════════════════════════════════
# card_service
# ════════════════════════════════════════════════

from app.api.services.card_service import CardService


def test_card_service_get_cards_returns_empty_list():
    result = CardService.get_cards()
    assert result == []


def test_card_service_get_cards_is_static():
    result1 = CardService.get_cards()
    result2 = CardService.get_cards()
    assert result1 == result2


# ════════════════════════════════════════════════
# user_response_schema
# ════════════════════════════════════════════════

from app.api.schemas.user_response_schema import AddressResponse, AddressSubmitResponse


def test_address_response_with_none():
    obj = AddressResponse(address=None)
    assert obj.address is None


def test_address_submit_response():
    obj = AddressSubmitResponse(status="ok")
    assert obj.status == "ok"


# ════════════════════════════════════════════════
# auth helpers – password_validator
# ════════════════════════════════════════════════

from app.auth.helpers.password_validator import validate_password


def test_password_validator_valid_password():
    # Should not raise
    validate_password("ValidPass1!")


def test_password_validator_invalid_raises_400():
    with pytest.raises(HTTPException) as exc_info:
        validate_password("weak")
    assert exc_info.value.status_code == 400
    assert exc_info.value.detail["code"] == "VALIDATION_ERROR"


def test_password_validator_empty_raises_400():
    with pytest.raises(HTTPException) as exc_info:
        validate_password("")
    assert exc_info.value.status_code == 400


# ════════════════════════════════════════════════
# auth helpers – reset_link
# ════════════════════════════════════════════════

from app.auth.helpers.reset_link import build_reset_link


def test_build_reset_link_contains_token():
    with patch("app.auth.helpers.reset_link.settings") as mock_settings:
        mock_settings.accounts_url = "https://example.com/"
        result = build_reset_link("abc123")
    assert "abc123" in result
    assert result.startswith("https://example.com/")


def test_build_reset_link_format():
    with patch("app.auth.helpers.reset_link.settings") as mock_settings:
        mock_settings.accounts_url = "https://app.example.com/"
        result = build_reset_link("token-xyz")
    assert result == "https://app.example.com/login?token=token-xyz"


# ════════════════════════════════════════════════
# contact_enum
# ════════════════════════════════════════════════

from app.core.enums.contact_enum import ErrorCode


def test_error_code_values():
    assert ErrorCode.ROW_ALREADY_EXISTS == "ROW_ALREADY_EXISTS"
    assert ErrorCode.INVALID_EMAIL == "INVALID_EMAIL"
    assert ErrorCode.INVALID_PHONE == "INVALID_PHONE"
    assert ErrorCode.VALIDATION_ERROR == "VALIDATION_ERROR"


def test_error_code_is_str():
    assert isinstance(ErrorCode.INVALID_EMAIL, str)


# ════════════════════════════════════════════════
# auth exceptions
# ════════════════════════════════════════════════

from app.auth.exceptions import CognitoError


def test_cognito_error_has_code_and_message():
    err = CognitoError("RESET_FAILED", "Something went wrong")
    assert err.code == "RESET_FAILED"
    assert err.message == "Something went wrong"


def test_cognito_error_is_exception():
    err = CognitoError("CODE", "msg")
    assert isinstance(err, Exception)


# ════════════════════════════════════════════════
# auth schemas – base
# ════════════════════════════════════════════════

from app.auth.schemas.base import UserProfileInfo


def test_user_profile_info_fields():
    obj = UserProfileInfo(email="user@example.com", type="FULL", is_blocked=False)
    assert obj.email == "user@example.com"
    assert obj.type == "FULL"
    assert obj.is_blocked is False


def test_user_profile_info_blocked():
    obj = UserProfileInfo(email="blocked@example.com", type="TEMPORARY", is_blocked=True)
    assert obj.is_blocked is True


# ════════════════════════════════════════════════
# api user validators
# ════════════════════════════════════════════════

from app.api.user.validators import validate_password as api_validate_password, PasswordValidationError


def test_api_validate_password_valid():
    # Should not raise
    api_validate_password("ValidPass1!")


def test_api_validate_password_invalid_raises():
    with pytest.raises(PasswordValidationError):
        api_validate_password("weak")


def test_password_validation_error_has_errors():
    err = PasswordValidationError(["too short", "no uppercase"])
    assert len(err.errors) == 2
    assert "too short" in err.errors

