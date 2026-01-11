from fastapi import APIRouter, Response
from typing import Union


from app.api.view.user_view import (
    send_temporary_password_view,
    user_log_in_view,
    set_password_view,
)


from app.api.user.schemas import (
    SendTemporaryPasswordRequest,
    SendTemporaryPasswordResponse,
    InitiateAuthRequest,
    InitiateAuthResponse,
    SetPasswordResponse,
    SetPasswordRequest,
    AuthResult,
)

router = APIRouter(prefix="/auth", tags=["User"])


@router.post("/send-temporary-password", response_model=SendTemporaryPasswordResponse)
async def send_temporary_password(request: SendTemporaryPasswordRequest):
    return await send_temporary_password_view(request)


@router.post("/login", response_model=Union[AuthResult, InitiateAuthResponse])
async def login(request: InitiateAuthRequest, response: Response):
    return await user_log_in_view(request=request, response=response)


@router.post("/user-set-password", response_model=SetPasswordResponse)
async def user_set_password(request: SetPasswordRequest):
    return await set_password_view(request=request)
