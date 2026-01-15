import app.core.exceptions

from fastapi import FastAPI
from app.api.routers.card_router import router as card_router
from app.api.endpoints.health import router as health_router
from app.api.api import api
from app.api.services.exception_handler import register_exception_handlers

app = FastAPI()

register_exception_handlers(app)

app.include_router(card_router)
app.include_router(health_router)
app.include_router(api)