from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler  # type: ignore[import-untyped]
from fastapi import FastAPI

from app.api.api import api
from app.captcha.views.captcha_view import router as captcha_router
from app.core.error_handling.exception_handler import register_exception_handlers
from app.profile.api_router import router as registration_router
from app.api.routers.auth_router import router as auth_router
from app.api.endpoints.health import router as health_router
from app.auth.api_router import router as password_router
from app.otp.views.otp_view import router as otp_router
from app.tasks.cleanup import delete_expired_temporary_users


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(delete_expired_temporary_users, "cron", minute=0)
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(lifespan=lifespan)

register_exception_handlers(app)
app.include_router(api)
app.include_router(registration_router)
app.include_router(password_router)
app.include_router(auth_router)
app.include_router(health_router)
app.include_router(otp_router)
app.include_router(captcha_router)

