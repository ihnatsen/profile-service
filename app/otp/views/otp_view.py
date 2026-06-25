from typing import Annotated

from fastapi import APIRouter, Depends
from redis.asyncio import Redis
from starlette import status
from starlette.responses import JSONResponse

from app.captcha.exceptions import (
    CaptchaInvalidError,
    CaptchaNetworkError,
    CaptchaTimeoutError,
)
from app.core.exceptions.custom_exceptions import (
    ResendCaptchaInvalidError,
    ResendCaptchaRequiredError,
    ResendCooldownError,
    ResendSpamError,
)
from app.core.utils import blocked_until
from app.otp.exceptions import (
    OTPEmailSendError,
    OTPExpiredError,
    OTPInvalidError,
    OTPLockedError,
    OTPNotFoundError,
    OTPStorageError,
)
from app.otp.helpers.get_redis import get_redis
from app.otp.schemas.request import OTPGenerateRequest, OTPValidateRequest
from app.otp.services.otp_service import OTPService

router = APIRouter(prefix="/otp", tags=["OTP"])


def _internal_error_response(
    http_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
) -> JSONResponse:
    return JSONResponse(
        {
            "code": "INTERNAL_ERROR",
            "message": "An internal server error occurred. Please try again later.",
        },
        status_code=http_status,
    )


def _captcha_invalid_response() -> JSONResponse:
    return JSONResponse(
        {
            "code": "CAPTCHA_INVALID",
            "message": "Invalid CAPTCHA response",
            "details": {"error_codes": ["invalid-input-response"]},
        },
        status_code=status.HTTP_400_BAD_REQUEST,
    )


def _locked_response(exc: OTPLockedError) -> JSONResponse:
    return JSONResponse(
        {
            "code": "USER_BLOCKED",
            "message": "Too many failed attempts. Please try again later.",
            "details": {"blocked_until": blocked_until(exc.seconds)},
        },
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
    )


def _handle_captcha_exception(exc: Exception):
    if isinstance(exc, ResendCaptchaRequiredError):
        return JSONResponse(
            {
                "code": "CAPTCHA_REQUIRED",
                "message": "CAPTCHA verification required",
                "details": {"captcha_site_key": "<site-key>"},
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if isinstance(exc, (ResendCaptchaInvalidError, CaptchaInvalidError)):
        return _captcha_invalid_response()
    if isinstance(exc, CaptchaTimeoutError):
        return JSONResponse(
            {"code": "CAPTCHA_INVALID", "message": "Captcha provider timeout"},
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        )
    if isinstance(exc, CaptchaNetworkError):
        return JSONResponse(
            {"code": "CAPTCHA_INVALID", "message": "Captcha provider error."},
            status_code=status.HTTP_502_BAD_GATEWAY,
        )
    return None


def _handle_rate_limit_exception(exc: Exception):
    if isinstance(exc, ResendSpamError):
        return JSONResponse(
            {
                "code": "RATE_LIMIT_EXCEEDED",
                "message": "Too many attempts. Please try again later.",
                "details": {"retry_after": 3600},
            },
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    if isinstance(exc, ResendCooldownError):
        return JSONResponse(
            {
                "code": "COOLDOWN_ACTIVE",
                "message": f"Please wait {exc.seconds} seconds before trying again",
                "details": {"cooldown_seconds": exc.seconds},
            },
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    return None


def _handle_otp_generate_error(exc: Exception):
    if isinstance(exc, OTPStorageError):
        return _internal_error_response()
    if isinstance(exc, OTPLockedError):
        return _locked_response(exc)
    if isinstance(exc, OTPEmailSendError):
        return _internal_error_response(status.HTTP_503_SERVICE_UNAVAILABLE)
    return None


def _handle_generate_exception(exc: Exception) -> JSONResponse:
    otp_response = _handle_otp_generate_error(exc)
    if otp_response is not None:
        return otp_response
    rate_limit_response = _handle_rate_limit_exception(exc)
    if rate_limit_response is not None:
        return rate_limit_response
    captcha_response = _handle_captcha_exception(exc)
    if captcha_response is not None:
        return captcha_response
    return _internal_error_response()


def _get_attempts_remaining(exc: OTPInvalidError):
    try:
        return exc.attempts_remaining  # type: ignore[name-defined]
    except Exception:
        return None


def _handle_validate_exception(exc: Exception) -> JSONResponse:
    if isinstance(exc, OTPExpiredError):
        return JSONResponse(
            {
                "code": "OTP_EXPIRED",
                "message": "OTP code has expired",
                "details": {
                    "attempts_remaining": None,
                    "resend_available": True,
                },
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if isinstance(exc, OTPNotFoundError):
        return JSONResponse(
            {
                "code": "OTP_INVALID",
                "message": "Invalid OTP code",
                "details": {"attempts_remaining": None},
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if isinstance(exc, OTPLockedError):
        return _locked_response(exc)
    if isinstance(exc, OTPInvalidError):
        return JSONResponse(
            {
                "code": "OTP_INVALID",
                "message": "Invalid OTP code",
                "details": {"attempts_remaining": _get_attempts_remaining(exc)},
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if isinstance(exc, OTPStorageError):
        return _internal_error_response()
    return _internal_error_response()


@router.post("/send")
async def generate_otp_endpoint(
    body: OTPGenerateRequest, redis: Annotated[Redis, Depends(get_redis)]
) -> JSONResponse:
    service = OTPService(redis)
    try:
        await service.generate(body.email, body.captcha_token)
    except Exception as exc:
        return _handle_generate_exception(exc)

    return JSONResponse({"success": True}, status_code=status.HTTP_200_OK)


@router.post("/verify")
async def validate_otp_endpoint(
    body: OTPValidateRequest, redis: Annotated[Redis, Depends(get_redis)]
) -> JSONResponse:
    service = OTPService(redis)
    try:
        await service.validate(body.email, body.code)
    except Exception as exc:
        return _handle_validate_exception(exc)

    return JSONResponse({"verified": True}, status_code=status.HTTP_200_OK)
