from fastapi import HTTPException, status

from app.captcha.services.captcha_service import CaptchaService
from app.core.config import settings



def get_captcha_service() -> CaptchaService:
    secret = settings.CAPTCHA_SECRET
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="CAPTCHA service not configured",
        )
    return CaptchaService(secret_key=secret)