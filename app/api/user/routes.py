import logging
from fastapi import APIRouter, Response
from typing import Union


from app.api.user.user_view import (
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

router = APIRouter()

logger = logging.getLogger(__name__)


@router.post("/send-temporary-password", response_model=SendTemporaryPasswordResponse)
async def send_temporary_password(request: SendTemporaryPasswordRequest):
    return await send_temporary_password_view(request)


@router.post("/login", response_model=Union[AuthResult, InitiateAuthResponse])
def login(request: InitiateAuthRequest, response: Response):
    return user_log_in_view(request=request, response=response)


@router.post("/user_set_password", response_model=SetPasswordResponse)
def user_set_password(request: SetPasswordRequest):
    return set_password_view(request=request)
