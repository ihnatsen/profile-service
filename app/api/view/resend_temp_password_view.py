from starlette.status import HTTP_204_NO_CONTENT
from fastapi import APIRouter, Depends, Response

from app.api.helper.dependencies import get_resend_temp_password_service
from app.api.services.resend_temp_password_service import ResendTemporaryPasswordService
from app.api.schemas.resend_temp_password_schemas.response import ResendTemporaryPasswordResponse
from app.api.schemas.resend_temp_password_schemas.request import ResendTemporaryPasswordRequest

router = APIRouter(prefix="/auth", tags=["User"])


@router.post(
    "/resend-temporary-password",
    response_model=ResendTemporaryPasswordResponse,
    summary="Resend Temporary Password",
)
async def resend_temporary_password(
    request: ResendTemporaryPasswordRequest,
    service: ResendTemporaryPasswordService = Depends(get_resend_temp_password_service),
) -> Response | ResendTemporaryPasswordResponse:
    """
    Endpoint to resend a temporary password to the user's email with rate limiting.
    """
    sent = await service.resend_temporary_password(request.email)
    # If user missing — return 204 No Content (don't reveal account existence)
    if not sent:
        return Response(status_code=HTTP_204_NO_CONTENT)

    return ResendTemporaryPasswordResponse(
        message="Temporary password sent successfully."
    )
