from fastapi import FastAPI

from app.api.api import api
from app.core.error_handling.exception_handler import register_exception_handlers
from app.profile.api_router import router as registration_router

app = FastAPI()

register_exception_handlers(app)
app.include_router(api)
app.include_router(registration_router)
