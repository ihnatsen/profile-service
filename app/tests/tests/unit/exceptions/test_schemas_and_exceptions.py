"""
Unit tests for auth response schemas, captcha exceptions, captcha deps.
"""

from unittest.mock import patch

import pytest
from fastapi import HTTPException

from app.auth.schemas.base import CamelModel, UserProfileInfo
from app.auth.schemas.response import (
    ErrorResponse,
    FieldError,
    FieldErrorsGroup,
    SuccessMessageResponse,
)
from app.captcha.exceptions import (
    CaptchaInvalidError,
    CaptchaNetworkError,
    CaptchaServiceError,
    CaptchaTimeoutError,
)
from app.captcha.helpers.deps import get_captcha_service


def test_success_message_response():
    """Should store and expose the message string correctly."""
    obj = SuccessMessageResponse(message="Done")
    assert obj.message == "Done"


def test_field_error_fields():
    """Should store key and message on a FieldError instance."""
    obj = FieldError(key="email", message="Invalid email")
    assert obj.key == "email"
    assert obj.message == "Invalid email"


def test_field_errors_group():
    """Should group errors under the correct field_name."""
    errors = [FieldError(key="email", message="Invalid")]
    obj = FieldErrorsGroup(field_name="email", errors=errors)
    assert obj.field_name == "email"
    assert len(obj.errors) == 1


def test_error_response_with_list_details():
    """Should accept a pre-built list of FieldErrorsGroup as details."""
    details = [
        FieldErrorsGroup(
            field_name="email", errors=[FieldError(key="email", message="Invalid")]
        )
    ]
    obj = ErrorResponse(
        code="VALIDATION_ERROR", message="Validation failed", details=details
    )
    assert obj.code == "VALIDATION_ERROR"
    assert len(obj.details) == 1


def test_error_response_convert_dict_to_nested():
    """Should auto-convert a dict details payload to a list of FieldErrorsGroup."""
    obj = ErrorResponse.model_validate(
        {
            "code": "VALIDATION_ERROR",
            "message": "Error",
            "details": {"email": [{"key": "email", "message": "Invalid"}]},
        }
    )
    assert obj.details is not None
    assert len(obj.details) == 1
    assert obj.details[0].field_name == "email"


def test_error_response_none_details():
    """Should allow details to be None."""
    obj = ErrorResponse(code="ERROR", message="Something failed", details=None)
    assert obj.details is None


def test_error_response_dict_multiple_fields():
    """Should convert a multi-field dict into one FieldErrorsGroup per field."""
    obj = ErrorResponse.model_validate(
        {
            "code": "VALIDATION_ERROR",
            "message": "Error",
            "details": {
                "email": [{"key": "email", "message": "bad"}],
                "phone": [{"key": "phone", "message": "bad"}],
            },
        }
    )
    field_names = {d.field_name for d in obj.details}
    assert "email" in field_names
    assert "phone" in field_names


def test_captcha_service_error_is_exception():
    """Should be a subclass of Exception."""
    err = CaptchaServiceError("base error")
    assert isinstance(err, Exception)


def test_captcha_timeout_error_is_captcha_service_error():
    """Should be a subclass of CaptchaServiceError."""
    err = CaptchaTimeoutError("timeout")
    assert isinstance(err, CaptchaServiceError)


def test_captcha_network_error_is_captcha_service_error():
    """Should be a subclass of CaptchaServiceError."""
    err = CaptchaNetworkError("network")
    assert isinstance(err, CaptchaServiceError)


def test_captcha_invalid_error_default_error_codes():
    """Should default to an empty error_codes list."""
    err = CaptchaInvalidError()
    assert err.error_codes == []
    assert isinstance(err, CaptchaServiceError)


def test_captcha_invalid_error_with_codes():
    """Should store all provided error codes."""
    err = CaptchaInvalidError(
        error_codes=["invalid-input-response", "timeout-or-duplicate"]
    )
    assert "invalid-input-response" in err.error_codes
    assert len(err.error_codes) == 2


def test_captcha_invalid_error_message():
    """Should include 'CAPTCHA' in the error message string."""
    err = CaptchaInvalidError()
    assert "CAPTCHA" in str(err)


def test_get_captcha_service_raises_500_when_not_configured():
    """Should raise HTTP 500 when the captcha secret is not configured."""
    with patch("app.captcha.helpers.deps.settings") as mock_settings:
        mock_settings.captcha_secret = None
        with pytest.raises(HTTPException) as exc_info:
            get_captcha_service()
    assert exc_info.value.status_code == 500


def test_get_captcha_service_returns_service_when_configured():
    """Should return a service instance when the captcha secret is set."""
    with patch("app.captcha.helpers.deps.settings") as mock_settings:
        mock_settings.captcha_secret = "test-secret"
        service = get_captcha_service()
    assert service is not None


def test_camel_model_is_base():
    """Should accept camelCase input and expose it as snake_case attributes."""

    class TestModel(CamelModel):
        some_field: str

    obj = TestModel(someField="hello")
    assert obj.some_field == "hello"


def test_user_profile_info_default_not_blocked():
    """Should correctly store is_blocked=False on a UserProfileInfo instance."""
    obj = UserProfileInfo(email="u@example.com", type="FULL", is_blocked=False)
    assert obj.is_blocked is False
