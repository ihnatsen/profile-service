from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from httpx import HTTPError, TimeoutException  # type: ignore[import]

from app.captcha.exceptions import CaptchaServiceError
from app.captcha.helpers.deps import get_captcha_service
from app.captcha.schemas.request import CaptchaValidationRequest
from app.captcha.schemas.response import CaptchaValidationResponse
from app.captcha.services.captcha_service import CaptchaService

router = APIRouter(prefix="/captcha", tags=["CAPTCHA"])


@router.post(
    "/validate",
    description="Validate a CAPTCHA token from the client against the CAPTCHA provider",
    status_code=status.HTTP_200_OK,
)
async def validate_captcha(
    data: CaptchaValidationRequest,
    request: Request,
    service: Annotated[CaptchaService, Depends(get_captcha_service)],
) -> CaptchaValidationResponse:
    try:
        result = await service.validate_captcha(
            response=data.response,
            remote_ip=data.remote_ip or (request.client.host if request.client else None),
        )

        if not result.success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "CAPTCHA validation failed",
                    "error_codes": result.error_codes,
                },
            )

        return result

    except TimeoutException as e:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="CAPTCHA service timed out",
        ) from e

    except HTTPError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Cannot reach CAPTCHA service",
        ) from e

    except CaptchaServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e),
        ) from e