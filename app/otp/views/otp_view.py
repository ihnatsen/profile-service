from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from redis.asyncio import Redis
from starlette import status
from starlette.responses import JSONResponse

from app.otp.helpers.account_closure_context import get_account_closure_context
from app.otp.helpers.exception_handlers import (
    handle_generate_exception,
    handle_validate_exception,
)
from app.otp.helpers.get_redis import get_redis
from app.otp.schemas.request import (
    AccountClosureOTPGenerateRequest,
    AccountClosureOTPValidateRequest,
    OTPGenerateBody,
    OTPValidateBody,
)
from app.otp.services.verification_token_service import (
    create_account_closure_verification_token,
)
from app.otp.services.otp_service import OTPService

router = APIRouter(prefix="/otp", tags=["OTP"])


@router.post("/send")
async def generate_otp_endpoint(
    body: OTPGenerateBody,
    redis: Annotated[Redis, Depends(get_redis)],
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> JSONResponse:
    service = OTPService(redis)
    try:
        if isinstance(body, AccountClosureOTPGenerateRequest):
            current_user, _, _, storage_identifier = await get_account_closure_context(
                body=body, authorization=authorization
            )
            await service.generate(
                current_user.email,
                body.captcha_token,
                storage_identifier=storage_identifier,
            )
        else:
            await service.generate(body.email, body.captcha_token)
    except HTTPException:
        raise
    except Exception as exc:
        return handle_generate_exception(exc)

    return JSONResponse({"success": True}, status_code=status.HTTP_200_OK)


@router.post("/verify")
async def validate_otp_endpoint(
    body: OTPValidateBody,
    redis: Annotated[Redis, Depends(get_redis)],
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> JSONResponse:
    service = OTPService(redis)
    try:
        if isinstance(body, AccountClosureOTPValidateRequest):
            (
                current_user,
                user,
                account_id,
                storage_identifier,
            ) = await get_account_closure_context(
                body=body, authorization=authorization
            )
            await service.validate(
                current_user.email,
                body.code,
                storage_identifier=storage_identifier,
            )
            token, ttl = create_account_closure_verification_token(
                cognito_sub=current_user.cognito_sub,
                user_id=cast(UUID, user.id),
                account_id=account_id,
            )
            return JSONResponse(
                {"verificationToken": token, "expiresIn": ttl},
                status_code=status.HTTP_200_OK,
            )
        await service.validate(body.email, body.code)
    except HTTPException:
        raise
    except Exception as exc:
        return handle_validate_exception(
            exc,
            unauthorized_otp_failure=isinstance(body, AccountClosureOTPValidateRequest),
        )

    return JSONResponse({"verified": True}, status_code=status.HTTP_200_OK)
