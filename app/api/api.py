from fastapi import APIRouter
from app.api.endpoints.health import router as health_router
from app.api.endpoints.card_router import router as card_router
from app.api.routers.auth_router import router as auth_user

api = APIRouter(prefix="/api", tags=["api"])

api.include_router(health_router)
api.include_router(card_router)
api.include_router(auth_user)
