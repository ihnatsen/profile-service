from contextlib import asynccontextmanager
import logging
import sys

from apscheduler.schedulers.asyncio import (
    AsyncIOScheduler,  # type: ignore[import-untyped]
)
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import time

from app.api.api import api
from app.auth.api_router import router as password_router
from app.captcha.views.captcha_view import router as captcha_router
from app.core.error_handling.exception_handler import register_exception_handlers
from app.core.openapi import setup_openapi
from app.otp.views.otp_view import router as otp_router
from app.profile.api_router import router as registration_router
from app.tasks.cleanup import delete_expired_temporary_users
from app.internal.profile_views import router as internal_profile_router
# ============ LOGGING CONFIGURATION ============
# Configure root logger
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),  # Print to console
        logging.FileHandler("app.log")      # Also save to file
    ]
)

# Set specific loggers
logger = logging.getLogger(__name__)
logging.getLogger("uvicorn").setLevel(logging.DEBUG)
logging.getLogger("uvicorn.access").setLevel(logging.DEBUG)
logging.getLogger("uvicorn.error").setLevel(logging.DEBUG)

# Disable noisy loggers
logging.getLogger("apscheduler").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=" * 80)
    logger.info("PROFILE-SERVICE STARTING...")
    logger.info("=" * 80)

    # Start scheduler
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(delete_expired_temporary_users, "cron", minute=0)
    scheduler.start()
    logger.info("Scheduler started")

    yield

    logger.info("Shutting down...")
    scheduler.shutdown()
    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ REQUEST LOGGING MIDDLEWARE ============
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests with details."""
    start_time = time.time()

    # Log request
    logger.info("=" * 60)
    logger.info(f"REQUEST: {request.method} {request.url.path}")
    logger.info(f"Query params: {dict(request.query_params)}")
    logger.info(f"Headers: {dict(request.headers)}")

    # Process request
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        logger.info(f"RESPONSE: {response.status_code} - Duration: {process_time:.3f}s")
        logger.info("=" * 60)
        return response
    except Exception as e:
        logger.error(f"EXCEPTION: {e}", exc_info=True)
        logger.info("=" * 60)
        raise


# ============ EXCEPTION HANDLING MIDDLEWARE ============
@app.middleware("http")
async def catch_exceptions(request: Request, call_next):
    """Catch any unhandled exceptions and log them."""
    try:
        return await call_next(request)
    except Exception as e:
        logger.error(f"Unhandled exception in {request.method} {request.url.path}: {e}", exc_info=True)
        raise


# ============ SETUP ============
# Setup OpenAPI
setup_openapi(app)

# Register exception handlers
register_exception_handlers(app)

# Include routers
app.include_router(api)
app.include_router(registration_router)
app.include_router(password_router)
app.include_router(otp_router)
app.include_router(internal_profile_router)
app.include_router(captcha_router)

# Log all registered routes
logger.info("=" * 80)
logger.info("Registered Routes:")
for route in app.routes:
    if hasattr(route, 'path') and hasattr(route, 'methods'):
        logger.info(f"  {route.methods} {route.path}")
logger.info("=" * 80)

logger.info("PROFILE-SERVICE STARTUP COMPLETE!")
logger.info("=" * 80)
