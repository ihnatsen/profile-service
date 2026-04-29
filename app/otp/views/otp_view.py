from typing import Annotated

from fastapi import APIRouter, Depends
from starlette import status
from starlette.responses import JSONResponse
from redis.asyncio import Redis
from app.otp.exceptions import (
    OTPNotFoundError,
    OTPInvalidError,
    OTPStorageError,
    OTPEmailSendError,
    OTPLockedError,
)
from app.captcha.exceptions import (
    CaptchaInvalidError,
    CaptchaNetworkError,
    CaptchaTimeoutError,
)
from app.core.exceptions.custom_exceptions import (
    ResendCaptchaRequiredError,
    ResendCaptchaInvalidError,
    ResendSpamError,
    ResendCooldownError,
)
from app.otp.helpers.get_redis import get_redis
from app.otp.schemas.request import OTPValidateRequest, OTPGenerateRequest
from app.otp.services.otp_service import OTPService
from app.core.utils import blocked_until


router = APIRouter(prefix="/otp", tags=["OTP"])


@router.post("/send")
async def generate_otp_endpoint(
    body: OTPGenerateRequest, redis: Annotated[Redis, Depends(get_redis)]
) -> JSONResponse:

    service = OTPService(redis)
    try:
        await service.generate(body.email, body.captcha_token)
    except OTPStorageError:
        return JSONResponse(
            {
                "code": "INTERNAL_ERROR",
                "message": "An internal server error occurred. Please try again later.",
            },
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    except ResendCaptchaRequiredError:
        return JSONResponse(
            {
                "code": "CAPTCHA_REQUIRED",
                "message": "CAPTCHA verification required",
                "details": {"captcha_site_key": "<site-key>"},
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except ResendCaptchaInvalidError:
        return JSONResponse(
            {
                "code": "CAPTCHA_INVALID",
                "message": "Invalid CAPTCHA response",
                "details": {"error_codes": ["invalid-input-response"]},
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except ResendSpamError:
        return JSONResponse(
            {
                "code": "RATE_LIMIT_EXCEEDED",
                "message": "Too many attempts. Please try again later.",
                "details": {"retry_after": 3600},
            },
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    except ResendCooldownError as e:
        # Resend cooldown active; include seconds in response
        return JSONResponse(
            {
                "code": "COOLDOWN_ACTIVE",
                "message": f"Please wait {e.seconds} seconds before trying again",
                "details": {"cooldown_seconds": e.seconds},
            },
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    except OTPLockedError as e:
        return JSONResponse(
            {
                "code": "USER_BLOCKED",
                "message": "Too many failed attempts. Please try again later.",
                "details": {"blocked_until": blocked_until(e.seconds)},
            },
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    except CaptchaInvalidError:
        return JSONResponse(
            {
                "code": "CAPTCHA_INVALID",
                "message": "Invalid CAPTCHA response",
                "details": {"error_codes": ["invalid-input-response"]},
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except CaptchaTimeoutError:
        return JSONResponse(
            {
                "code": "CAPTCHA_INVALID",
                "message": "Captcha provider timeout",
            },
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        )
    except CaptchaNetworkError:
        return JSONResponse(
            {"code": "CAPTCHA_INVALID", "message": "Captcha provider error."},
            status_code=status.HTTP_502_BAD_GATEWAY,
        )
    except OTPInvalidError:
        # invalid email format or other invalid input
        return JSONResponse(
            {"code": "OTP_INVALID", "message": "Invalid or expired OTP code"},
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
    except OTPEmailSendError:
        return JSONResponse(
            {
                "code": "INTERNAL_ERROR",
                "message": "An internal server error occurred. Please try again later.",
            },
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except Exception:
        return JSONResponse(
            {"code": "INTERNAL_ERROR", "message": "An internal server error occurred. Please try again later."},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return JSONResponse({"success": True}, status_code=status.HTTP_200_OK)


@router.post("/verify")
async def validate_otp_endpoint(
    body: OTPValidateRequest, redis: Annotated[Redis, Depends(get_redis)]
) -> JSONResponse:
    service = OTPService(redis)
    try:
        await service.validate(body.email, body.code)
    except OTPNotFoundError:
        # expired
        return JSONResponse(
            {
                "code": "OTP_INVALID",
                "message": "Invalid or expired OTP code",
                "details": {"attempts_remaining": None},
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except OTPLockedError as e:
        return JSONResponse(
            {
                "code": "USER_BLOCKED",
                "message": "Too many failed attempts. Please try again later.",
                "details": {"blocked_until": blocked_until(e.seconds)},
            },
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    except OTPInvalidError as e:
        # invalid 6-digit code
        # OTPInvalidError may carry attempts_remaining
        attempts = None
        try:
            attempts = e.attempts_remaining  # type: ignore[name-defined]
        except Exception:
            attempts = None
        return JSONResponse(
            {
                "code": "OTP_INVALID",
                "message": "Invalid or expired OTP code",
                "details": {"attempts_remaining": attempts},
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except OTPStorageError:
        return JSONResponse(
            {"code": "INTERNAL_ERROR", "message": "An internal server error occurred. Please try again later."},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    except Exception:
        return JSONResponse(
            {"code": "INTERNAL_ERROR", "message": "An internal server error occurred. Please try again later."},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return JSONResponse({"verified": True}, status_code=status.HTTP_200_OK)
