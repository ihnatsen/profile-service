from starlette.status import HTTP_204_NO_CONTENT
from typing import Annotated

from fastapi import APIRouter, Depends, Response, Request

from app.api.helper.dependencies import (
    get_resend_temp_password_service,
)
from app.api.services import (
    resend_temp_password_service,
)
from app.api.schemas.resend_temp_password_schemas import (
    request as resend_request,
)

ResendTemporaryPasswordService = (
    resend_temp_password_service.ResendTemporaryPasswordService
)
ResendTemporaryPasswordRequest = (
    resend_request.ResendTemporaryPasswordRequest
)

router = APIRouter(prefix="/auth", tags=["User"])


@router.post(
    "/temporary-password/resend",
    summary="Resend Temporary Password",
    status_code=HTTP_204_NO_CONTENT,
    responses={204: {"description": "Password resent successfully"}},
)
async def resend_temporary_password(
    request: ResendTemporaryPasswordRequest,
    http_request: Request,
    service: Annotated[
        ResendTemporaryPasswordService,
        Depends(get_resend_temp_password_service),
    ],
) -> Response:
    """Resend a temporary password to the user's email with rate limiting."""
    remote_ip = http_request.client.host if http_request.client else None

    await service.resend_temporary_password(
        email=request.email,
        captcha_token=request.captcha_token,
        remote_ip=remote_ip,
    )
    return Response(status_code=HTTP_204_NO_CONTENT)
