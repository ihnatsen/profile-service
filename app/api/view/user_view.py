from fastapi import Response, status, HTTPException
from app.api.services.auth_service import AuthService
from app.api.user.schemas import (
    SendTemporaryPasswordRequest,
    SendTemporaryPasswordResponse,
    InitiateAuthRequest,
    InitiateAuthResponse,
    SetPasswordRequest,
    SetPasswordResponse,
    AuthResult,
)

async def send_temporary_password_view(request: SendTemporaryPasswordRequest) -> SendTemporaryPasswordResponse:
    try:
        password = await AuthService.create_user_with_temporary_password(request.email)
        await AuthService.send_temporary_password_email(request.email, password)
        return SendTemporaryPasswordResponse(
            message="Temporary password has been sent to your email."
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))


async def user_log_in_view(request: InitiateAuthRequest, response: Response) -> InitiateAuthResponse | AuthResult:
    try:
        auth_result = await AuthService.authenticate_user(request.email, request.temporary_password)
        response.status_code = status.HTTP_200_OK
        return auth_result
    except PermissionError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))


async def set_password_view(request: SetPasswordRequest) -> SetPasswordResponse:
    try:
        return await AuthService.set_new_password(request.email, request.new_password, request.session)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=e.args[0])
    except PermissionError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))