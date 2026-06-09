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
from app.profile.services.temporary_password_delivery import deliver_new_temporary_password
from app.profile.services.user_repository_service import user_repository


def _http(status_code: int, detail) -> HTTPException:
    return HTTPException(status_code=status_code, detail=detail)


async def _deliver_temp_password(request: SendTemporaryPasswordRequest) -> None:
    async with async_session_local() as session:
        user = await user_repository.find_by_email(session, str(request.email))
        if user is None:
            raise NotFoundException()
        await deliver_new_temporary_password(
            session,
            email=str(request.email),
            user_id=cast(UUID, user.id),
        )


def _handle_temp_password_error(e: Exception) -> None:
    if isinstance(e, NotFoundException):
        raise _http(status.HTTP_404_NOT_FOUND, "User not found")
    if isinstance(e, ValidationException):
        raise e
    if isinstance(e, ValueError):
        raise _http(status.HTTP_409_CONFLICT, str(e))
    if isinstance(e, RuntimeError):
        raise _http(status.HTTP_500_INTERNAL_SERVER_ERROR, str(e))
    raise e


def _handle_not_found(e: NotFoundException) -> None:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="User not found",
    ) from e


def _handle_common_errors(e: Exception) -> None:
    if isinstance(e, ValidationException):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.details) from e
    if isinstance(e, ValueError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    if isinstance(e, RuntimeError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        ) from e
    raise e


def _handle_auth_errors(e: Exception) -> None:
    if isinstance(e, ValueError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.args[0]) from e
    if isinstance(e, PermissionError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)) from e
    if isinstance(e, LookupError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    if isinstance(e, RuntimeError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        ) from e
    raise e


async def send_temporary_password_view(
    request: SendTemporaryPasswordRequest,
) -> SendTemporaryPasswordResponse:
    try:
        await _deliver_temp_password(request)
        return SendTemporaryPasswordResponse(
            message="Temporary password has been sent to your email."
        )
    except Exception as e:
        _handle_temp_password_error(e)
        raise


def _handle_login_error(e: Exception) -> None:
    if isinstance(e, UnauthorizedException):
        raise e
    if isinstance(e, PermissionError):
        raise _http(status.HTTP_401_UNAUTHORIZED, str(e))
    if isinstance(e, LookupError):
        raise _http(status.HTTP_404_NOT_FOUND, str(e))
    if isinstance(e, RuntimeError):
        raise _http(status.HTTP_500_INTERNAL_SERVER_ERROR, str(e))
    raise e


async def user_log_in_view(
    request: InitiateAuthRequest, response: Response
) -> LoginResponse:
    try:
        result = await AuthService.authenticate_user(request.email, request.password)
        response.status_code = status.HTTP_200_OK
        return result
    except Exception as e:
        _handle_login_error(e)
        raise


async def _set_permanent_password(request: SetPasswordRequest) -> SetPasswordResponse:
    response = await AuthService.set_new_password(
        request.email, request.password, request.session
    )
    async with async_session_local() as session:
        await user_repository.mark_user_as_permanent(session, str(request.email))
    return response


def _handle_set_password_error(e: Exception) -> None:
    if isinstance(e, (UnauthorizedException, NotFoundException)):
        raise e
    if isinstance(e, ValueError):
        raise _http(status.HTTP_400_BAD_REQUEST, e.args[0])
    if isinstance(e, PermissionError):
        raise _http(status.HTTP_401_UNAUTHORIZED, str(e))
    if isinstance(e, RuntimeError):
        raise _http(status.HTTP_500_INTERNAL_SERVER_ERROR, str(e))
    raise e


async def set_password_view(request: SetPasswordRequest) -> SetPasswordResponse:
    try:
        return await _set_permanent_password(request)
    except Exception as e:
        _handle_set_password_error(e)
        raise


async def sign_out_view(request: SignOutRequest) -> SignOutResponse:
    access_token = request.accessToken.strip()

    if access_token.startswith("Bearer "):
        access_token = access_token.removeprefix("Bearer ").strip()

    if not access_token:
        raise _http(status.HTTP_401_UNAUTHORIZED, "Access token is required")

    try:
        await AuthService.sign_out(access_token)
        return SignOutResponse(message="Signed out successfully")
    except RuntimeError as e:
        raise _http(status.HTTP_500_INTERNAL_SERVER_ERROR, str(e))
