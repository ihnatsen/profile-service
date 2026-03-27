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
)
from app.otp.helpers.get_redis import get_redis
from app.otp.schemas.request import OTPValidateRequest, OTPGenerateRequest
from app.otp.services.otp_service import OTPService


router = APIRouter(prefix="/otp", tags=["OTP"])


@router.post("/send")
async def generate_otp_endpoint(
    body: OTPGenerateRequest, redis: Annotated[Redis, Depends(get_redis)]
) -> JSONResponse:

    service = OTPService(redis)
    try:
        await service.generate(body.identifier)
    except OTPStorageError:
        return JSONResponse(
            {"message": "Failed to generate OTP. Try again later."},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    except OTPInvalidError:
        return JSONResponse(
            {"message": "Invalid email address."},
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except OTPEmailSendError:
        return JSONResponse(
            {"message": "OTP generated but email sending failed."},
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except Exception:
        return JSONResponse(
            {"message": "Unexpected error while generating OTP."},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return JSONResponse(
        {"message": "OTP sent to your email."},
        status_code=status.HTTP_200_OK,
    )


@router.post("/verify")
async def validate_otp_endpoint(
    body: OTPValidateRequest, redis: Annotated[Redis, Depends(get_redis)]
) -> JSONResponse:
    service = OTPService(redis)
    try:
        await service.validate(body.identifier, body.otp)
    except OTPNotFoundError:
        return JSONResponse(
            {"message": "OTP expired or not found."},
            status_code=status.HTTP_404_NOT_FOUND,
        )
    except OTPInvalidError:
        return JSONResponse(
            {"message": "Invalid OTP."},
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except OTPStorageError:
        return JSONResponse(
            {"message": "Redis internal error."},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    except Exception:
        return JSONResponse(
            {"message": "Unexpected validation error."},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return JSONResponse(
        {"message": "OTP validated successfully."},
        status_code=status.HTTP_200_OK,
    )
