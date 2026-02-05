from fastapi import APIRouter

from app.api.endpoints.health import router as health_router
from app.api.endpoints.card_router import router as card_router

api = APIRouter()

api.include_router(health_router)
api.include_router(card_router)
