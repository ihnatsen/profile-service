from fastapi import Response, status, HTTPException
from app.api.services.auth_service import AuthService
from app.api.user.schemas.user import AuthResult
from app.api.user.schemas.request import (
    SetPasswordRequest,
    InitiateAuthRequest,
    SendTemporaryPasswordRequest,
)
from app.api.user.schemas.response import (
    SetPasswordResponse,
    InitiateAuthResponse,
    SendTemporaryPasswordResponse,
)


async def send_temporary_password_view(
    request: SendTemporaryPasswordRequest,
) -> SendTemporaryPasswordResponse:
    """Create a user with a temporary password and send it via email."""
    try:
        password = await AuthService.create_user_with_temporary_password(request.email)
        await AuthService.send_temporary_password_email(request.email, password)
        return SendTemporaryPasswordResponse(
            message="Temporary password has been sent to your email."
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


async def user_log_in_view(
    request: InitiateAuthRequest, response: Response
) -> InitiateAuthResponse | AuthResult:
    """Create a user with a temporary password and send it via email."""
    try:
        auth_result = await AuthService.authenticate_user(
            request.email, request.temporary_password
        )
        response.status_code = status.HTTP_200_OK
        return auth_result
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
        return await AuthService.set_new_password(
            request.email, request.new_password, request.session
        )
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
