from typing import cast
from uuid import UUID

from fastapi import HTTPException, Response, status

from app.api.services.auth_service import AuthService
from app.api.user.schemas.request import (
    InitiateAuthRequest,
    SendTemporaryPasswordRequest,
    SetPasswordRequest,
    SignOutRequest,
)
from app.api.user.schemas.response import (
    SendTemporaryPasswordResponse,
    SetPasswordResponse,
    SignOutResponse,
)
from app.api.user.schemas.user import LoginResponse
from app.core.db.database import async_session_local
from app.core.exceptions.custom_exceptions import (
    NotFoundException,
    UnauthorizedException,
    ValidationException,
)
from app.core.utils.redirect_utils import resolve_redirect_target
from app.profile.services.temporary_password_delivery import (
    deliver_new_temporary_password,
)
from app.profile.services.user_repository_service import user_repository


def _handle_not_found(e: NotFoundException) -> None:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="User not found",
    ) from e


def _handle_common_errors(e: Exception) -> None:
    if isinstance(e, ValidationException):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=e.details
        ) from e
    if isinstance(e, ValueError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    if isinstance(e, RuntimeError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        ) from e
    raise e


def _handle_auth_errors(e: Exception) -> None:
    if isinstance(e, ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=e.args[0]
        ) from e
    if isinstance(e, PermissionError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)
        ) from e
    if isinstance(e, LookupError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)
        ) from e
    if isinstance(e, RuntimeError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        ) from e
    raise e


async def send_temporary_password_view(
    request: SendTemporaryPasswordRequest,
) -> SendTemporaryPasswordResponse:
    """Resend temporary password for an existing profile (no Cognito-only create)."""
    try:
        async with async_session_local() as session:
            user = await user_repository.find_by_email(session, str(request.email))
            if user is None:
                raise NotFoundException()
            await deliver_new_temporary_password(
                session,
                email=str(request.email),
                user_id=cast(UUID, user.id),
            )
        return SendTemporaryPasswordResponse(
            message="Temporary password has been sent to your email."
        )
    except NotFoundException as e:
        _handle_not_found(e)
        raise
    except Exception as e:
        _handle_common_errors(e)
        raise


async def user_log_in_view(
    request: InitiateAuthRequest, response: Response
) -> LoginResponse:
    """Authenticate user and return login result."""
    await AuthService._check_signin_rate_limit(request.email)
    try:
        async with async_session_local() as session:
            user = await user_repository.find_by_email(session, str(request.email))
        if user is None:
            raise LookupError("Email doesn't exist. Please check and try again")
        result = await AuthService.authenticate_user(request.email, request.password)
        result.redirect_target = resolve_redirect_target(request.redirect_target)
        response.status_code = status.HTTP_200_OK
        return result
    except UnauthorizedException:
        await AuthService._handle_failed_signin(request.email)
        raise
    except Exception as e:
        _handle_auth_errors(e)
        raise


async def set_password_view(request: SetPasswordRequest) -> SetPasswordResponse:
    """Set a new permanent password for the user."""
    try:
        result = await AuthService.set_new_password(
            request.email, request.password, request.session
        )
        async with async_session_local() as session:
            await user_repository.mark_user_as_permanent(session, str(request.email))
        return result
    except Exception as e:
        _handle_auth_errors(e)
        raise


async def sign_out_view(request: SignOutRequest) -> SignOutResponse:
    """Sign out user by invalidating Cognito access token."""
    access_token = request.accessToken.strip()

    if access_token.startswith("Bearer "):
        access_token = access_token.removeprefix("Bearer ").strip()

    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token is required",
        )

    try:
        await AuthService.sign_out(access_token)
        return SignOutResponse(message="Signed out successfully")
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e
