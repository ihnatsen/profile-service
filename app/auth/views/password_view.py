from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.helpers.dependencies import get_cognito_service, get_profile_service
from app.core.db.deps import get_db
from app.auth.schemas.base import ForgotPasswordSchema, ConfirmPasswordSchema
from app.auth.services.cognito_service import CognitoService
from app.auth.services.forgot_password_service import ForgotPasswordService
from app.profile.services.profile_create_service import ProfileService
from app.auth.helpers.password_validator import validate_password
from app.core.error_handling.error_collector import ValidationErrorCollector
from app.core.enums.errors import ErrorReason
from app.core.exceptions.custom_exceptions import ValidationException

router = APIRouter(prefix="/auth/password/recovery", tags=["Authentication"])


@router.post("/initiate")
async def forgot_password(
    request: ForgotPasswordSchema,
    cognito: CognitoService = Depends(get_cognito_service),
    profile_service: ProfileService = Depends(get_profile_service),
    db: AsyncSession = Depends(get_db),  # Inject DB session
):
    collector = ValidationErrorCollector()
    service = ForgotPasswordService(cognito, profile_service)

    try:
        # Pass DB session to service
        await service.request_reset(request.email, db)
    except ValidationException as exc:
        for err in exc.errors:
            collector.add_error(err.reason, err.message)
    except Exception as exc:
        collector.add_error(ErrorReason.INVALID, str(exc))

    collector.raise_if_errors()

    return {"code": "SUCCESS", "message": "If the email exists, a reset code was sent"}


@router.post("/complete")
async def confirm_forgot_password(
    request: ConfirmPasswordSchema,
    cognito: CognitoService = Depends(get_cognito_service),
):
    collector = ValidationErrorCollector()

    try:
        validate_password(request.new_password)
    except ValidationException as exc:
        for err in exc.errors:
            collector.add_error(err.reason, err.message)
    except Exception as exc:
        collector.add_error(ErrorReason.FORMAT, str(exc))

    try:
        await cognito.reset_password(request.email, request.code, request.new_password)
    except Exception:
        collector.add_error(
            ErrorReason.INVALID,
            "Password reset failed. Please try again."
        )

    collector.raise_if_errors()

    return {"code": "SUCCESS", "message": "Password reset successfully"}
