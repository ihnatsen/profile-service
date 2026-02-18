from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.helpers.dependencies import get_cognito_service, get_profile_service
from app.core.db.deps import get_db
from app.auth.schemas.base import ForgotPasswordSchema, ConfirmPasswordSchema
from app.auth.schemas.response import SuccessMessageResponse
from app.auth.services.cognito_service import CognitoService
from app.auth.services.forgot_password_service import ForgotPasswordService
from app.profile.services.profile_create_service import ProfileService
from app.auth.helpers.password_validator import validate_password

router = APIRouter(prefix="/auth/password/recovery", tags=["Authentication"])


@router.post(
    "/initiate",
    response_model=SuccessMessageResponse,
)
async def forgot_password(
    request: ForgotPasswordSchema,
    cognito: CognitoService = Depends(get_cognito_service),
    profile_service: ProfileService = Depends(get_profile_service),
    db: AsyncSession = Depends(get_db),
) -> SuccessMessageResponse:
    service = ForgotPasswordService(cognito, profile_service)
    await service.request_reset(request.email, db)

    return SuccessMessageResponse(
        message="If the email exists, a reset code was sent"
    )


@router.post(
    "/complete",
    response_model=SuccessMessageResponse,
)
async def confirm_forgot_password(
    request: ConfirmPasswordSchema,
    cognito: CognitoService = Depends(get_cognito_service),
) -> SuccessMessageResponse:
    # Validate new password
    validate_password(request.new_password)

    # Reset password
    await cognito.reset_password(request.email, request.code, request.new_password)

    return SuccessMessageResponse(
        message="Password reset successfully"
    )
