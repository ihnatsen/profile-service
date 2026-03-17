from fastapi import FastAPI

from app.api.api import api
from app.captcha.views.captcha_view import router as captcha_router
from app.core.error_handling.exception_handler import register_exception_handlers
from app.profile.api_router import router as registration_router
from app.api.routers.auth_router import router as auth_router
from app.api.endpoints.health import router as health_router
from app.auth.api_router import router as password_router
from app.otp.views.otp_view import router as otp_router


app = FastAPI()

register_exception_handlers(app)
app.include_router(api)
app.include_router(registration_router)
app.include_router(password_router)
app.include_router(auth_router)
app.include_router(health_router)
app.include_router(otp_router)
app.include_router(captcha_router)

