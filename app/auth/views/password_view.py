from fastapi import APIRouter, Body, Depends

from app.core.validators.auth.dependencies import get_cognito_service, get_profile_service
from app.core.validators.auth.password_validator import validate_password
from app.auth.schemas.base import ForgotPasswordSchema, TokenPasswordResetSchema
from app.auth.schemas.response import SuccessMessageResponse
from app.services.auth.cognito_service import CognitoService
from app.services.auth.forgot_password_service import ForgotPasswordService
from app.core.db.database import async_session_local
from app.services.profile.profile_create_service import ProfileService

router = APIRouter(prefix="/auth/password/recovery", tags=["Authentication"])


@router.post(
    "/initiate",
    response_model=SuccessMessageResponse,
)
async def forgot_password(
    request: ForgotPasswordSchema,
    cognito: CognitoService = Depends(get_cognito_service),
    profile_service: ProfileService = Depends(get_profile_service),
) -> SuccessMessageResponse:
    async with async_session_local() as db:
        service = ForgotPasswordService(cognito, profile_service)
        await service.request_reset(request.email, db)

    return SuccessMessageResponse(message="If the email exists, a reset link was sent")


@router.post(
    "/validate-token",
    response_model=SuccessMessageResponse,
)
async def validate_reset_token(
    token: str = Body(...),
    cognito: CognitoService = Depends(get_cognito_service),
    profile_service: ProfileService = Depends(get_profile_service),
) -> SuccessMessageResponse:
    async with async_session_local() as db:
        service = ForgotPasswordService(cognito, profile_service)
        await service.validate_token(token, db)

    return SuccessMessageResponse(message="Token is valid")


@router.post(
    "/complete",
    response_model=SuccessMessageResponse,
)
async def confirm_forgot_password(
    request: TokenPasswordResetSchema,
    cognito: CognitoService = Depends(get_cognito_service),
    profile_service: ProfileService = Depends(get_profile_service),
) -> SuccessMessageResponse:
    validate_password(request.new_password)

    async with async_session_local() as db:
        service = ForgotPasswordService(cognito, profile_service)
        await service.reset_password_with_token(
            token=request.token,
            new_password=request.new_password,
            confirm_password=request.confirm_password,
            db=db,
        )

    return SuccessMessageResponse(message="Password reset successfully")
