from typing import cast
from uuid import UUID

from fastapi import Response, status, HTTPException
from app.api.services.auth_service import AuthService
from app.core.db.database import async_session_local
from app.core.exceptions.custom_exceptions import NotFoundException, ValidationException
from app.profile.services.temporary_password_delivery import deliver_new_temporary_password
from app.profile.services.user_repository_service import user_repository
from app.api.user.schemas.request import (
    SetPasswordRequest,
    InitiateAuthRequest,
    SendTemporaryPasswordRequest,
    SignOutRequest,
)
from app.api.user.schemas.response import (
    SetPasswordResponse,
    SendTemporaryPasswordResponse,
    SignOutResponse,
)
from app.api.user.schemas.user import LoginResponse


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
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.details)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


async def user_log_in_view(
    request: InitiateAuthRequest, response: Response
) -> LoginResponse:
    """Authenticate user and return login result."""
    try:
        result = await AuthService.authenticate_user(
            request.email, request.password
        )
        response.status_code = status.HTTP_200_OK
        return result
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


async def set_password_view(request: SetPasswordRequest) -> SetPasswordResponse:
    """Set a new permanent password for the user."""
    try:
        response = await AuthService.set_new_password(
            request.email, request.password, request.session
        )
        async with async_session_local() as session:
            await user_repository.mark_user_as_permanent(session, str(request.email))
        return response
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.args[0])
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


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
        )
