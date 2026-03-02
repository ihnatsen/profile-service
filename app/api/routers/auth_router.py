from fastapi import APIRouter, Response
from typing import Union


from app.api.view.auth_view import (
    send_temporary_password_view,
    user_log_in_view,
    set_password_view,
)


from app.api.user.schemas.user import AuthResult
from app.api.user.schemas.request import (
    SendTemporaryPasswordRequest,
    InitiateAuthRequest,
    SetPasswordRequest,
)


from app.api.user.schemas.response import (
    SendTemporaryPasswordResponse,
    InitiateAuthResponse,
    SetPasswordResponse,
)

router = APIRouter(prefix="/auth", tags=["User"])
"""
Authentication router.

This router handles all user authentication-related endpoints:

- Sending temporary passwords
- User login
- Setting or updating user passwords

Each endpoint calls the corresponding view function to perform the business logic
and returns a structured response model.
"""


@router.post("/send-temporary-password", response_model=SendTemporaryPasswordResponse)
async def send_temporary_password(request: SendTemporaryPasswordRequest):
    return await send_temporary_password_view(request)


@router.post("/sign-in", response_model=Union[AuthResult, InitiateAuthResponse])
async def login(request: InitiateAuthRequest, response: Response):
    return await user_log_in_view(request=request, response=response)


@router.post("/password/permanent", response_model=SetPasswordResponse)
async def user_set_password(request: SetPasswordRequest):
    return await set_password_view(request=request)
