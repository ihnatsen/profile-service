from fastapi import APIRouter

from app.otp.views.otp_view import router as otp_router

router = APIRouter(tags=["OTP"])
router.include_router(otp_router)
