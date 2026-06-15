from fastapi import APIRouter

from app.captcha.views.captcha_view import router as captcha_router

router = APIRouter(tags=["Captcha"])
router.include_router(captcha_router)
