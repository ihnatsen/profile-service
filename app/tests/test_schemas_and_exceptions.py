"""
Unit tests for auth response schemas, captcha exceptions, captcha deps.
"""

import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException


# ════════════════════════════════════════════════
# auth schemas – response.py
# ════════════════════════════════════════════════

from app.auth.schemas.response import (
    SuccessMessageResponse,
    FieldError,
    FieldErrorsGroup,
    ErrorResponse,
)


def test_success_message_response():
    obj = SuccessMessageResponse(message="Done")
    assert obj.message == "Done"


def test_field_error_fields():
    obj = FieldError(key="email", message="Invalid email")
    assert obj.key == "email"
    assert obj.message == "Invalid email"


def test_field_errors_group():
    errors = [FieldError(key="email", message="Invalid")]
    obj = FieldErrorsGroup(field_name="email", errors=errors)
    assert obj.field_name == "email"
    assert len(obj.errors) == 1


def test_error_response_with_list_details():
    details = [
        FieldErrorsGroup(
            field_name="email",
            errors=[FieldError(key="email", message="Invalid")]
        )
    ]
    obj = ErrorResponse(code="VALIDATION_ERROR", message="Validation failed", details=details)
    assert obj.code == "VALIDATION_ERROR"
    assert len(obj.details) == 1


def test_error_response_convert_dict_to_nested():
    """dict details should be auto-converted to list of FieldErrorsGroup."""
    obj = ErrorResponse.model_validate({
        "code": "VALIDATION_ERROR",
        "message": "Error",
        "details": {
            "email": [{"key": "email", "message": "Invalid"}]
        }
    })
    assert obj.details is not None
    assert len(obj.details) == 1
    assert obj.details[0].field_name == "email"


def test_error_response_none_details():
    obj = ErrorResponse(code="ERROR", message="Something failed", details=None)
    assert obj.details is None


def test_error_response_dict_multiple_fields():
    obj = ErrorResponse.model_validate({
        "code": "VALIDATION_ERROR",
        "message": "Error",
        "details": {
            "email": [{"key": "email", "message": "bad"}],
            "phone": [{"key": "phone", "message": "bad"}],
        }
    })
    field_names = {d.field_name for d in obj.details}
    assert "email" in field_names
    assert "phone" in field_names


# ════════════════════════════════════════════════
# captcha exceptions
# ════════════════════════════════════════════════

from app.captcha.exceptions import (
    CaptchaServiceError,
    CaptchaTimeoutError,
    CaptchaNetworkError,
    CaptchaInvalidError,
)


def test_captcha_service_error_is_exception():
    err = CaptchaServiceError("base error")
    assert isinstance(err, Exception)


def test_captcha_timeout_error_is_captcha_service_error():
    err = CaptchaTimeoutError("timeout")
    assert isinstance(err, CaptchaServiceError)


def test_captcha_network_error_is_captcha_service_error():
    err = CaptchaNetworkError("network")
    assert isinstance(err, CaptchaServiceError)


def test_captcha_invalid_error_default_error_codes():
    err = CaptchaInvalidError()
    assert err.error_codes == []
    assert isinstance(err, CaptchaServiceError)


def test_captcha_invalid_error_with_codes():
    err = CaptchaInvalidError(error_codes=["invalid-input-response", "timeout-or-duplicate"])
    assert "invalid-input-response" in err.error_codes
    assert len(err.error_codes) == 2


def test_captcha_invalid_error_message():
    err = CaptchaInvalidError()
    assert "CAPTCHA" in str(err)


# ════════════════════════════════════════════════
# captcha helpers – deps.py
# ════════════════════════════════════════════════

from app.captcha.helpers.deps import get_captcha_service


def test_get_captcha_service_raises_500_when_not_configured():
    with patch("app.captcha.helpers.deps.settings") as mock_settings:
        mock_settings.captcha_secret = None
        with pytest.raises(HTTPException) as exc_info:
            get_captcha_service()
    assert exc_info.value.status_code == 500


def test_get_captcha_service_returns_service_when_configured():
    with patch("app.captcha.helpers.deps.settings") as mock_settings:
        mock_settings.captcha_secret = "test-secret"
        service = get_captcha_service()
    assert service is not None


# ════════════════════════════════════════════════
# auth schemas – base.py extra coverage
# ════════════════════════════════════════════════

from app.auth.schemas.base import UserProfileInfo, CamelModel


def test_camel_model_is_base():
    # CamelModel should be instantiable
    class TestModel(CamelModel):
        some_field: str

    obj = TestModel(someField="hello")
    assert obj.some_field == "hello"


def test_user_profile_info_default_not_blocked():
    obj = UserProfileInfo(email="u@example.com", type="FULL", is_blocked=False)
    assert obj.is_blocked is False