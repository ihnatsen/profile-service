from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from httpx import HTTPError, TimeoutException  # type: ignore[import]

from app.captcha.exceptions import CaptchaInvalidError, CaptchaServiceError
from app.captcha.helpers.deps import get_captcha_service
from app.captcha.schemas.request import CaptchaValidationRequest
from app.captcha.schemas.response import CaptchaValidationResponse
from app.captcha.services.captcha_service import CaptchaService

router = APIRouter(prefix="/captcha", tags=["CAPTCHA"])


def _handle_captcha_exception(e: Exception) -> None:
    if isinstance(e, TimeoutException):
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="CAPTCHA service timed out",
        ) from e
    if isinstance(e, CaptchaInvalidError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "CAPTCHA validation failed",
                "error_codes": e.error_codes,
            },
        ) from e
    if isinstance(e, (HTTPError, CaptchaServiceError)):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "Cannot reach CAPTCHA service" if isinstance(e, HTTPError) else str(e)
            ),
        ) from e
    raise e


@router.post(
    "/validate",
    description=(
        "Validate a CAPTCHA token from the client against the CAPTCHA provider"
    ),
    status_code=status.HTTP_200_OK,
)
async def validate_captcha(
    data: CaptchaValidationRequest,
    request: Request,
    service: Annotated[CaptchaService, Depends(get_captcha_service)],
) -> CaptchaValidationResponse:
    try:
        return await service.validate_captcha(
            response=data.response,
            remote_ip=(
                data.remote_ip or (request.client.host if request.client else None)
            ),
        )
    except Exception as e:
        _handle_captcha_exception(e)
        raise
