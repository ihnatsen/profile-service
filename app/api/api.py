from fastapi import APIRouter

from app.api.endpoints.health import router as health_router
from app.api.endpoints.card_router import router as card_router
from app.api.routers.auth_router import router as auth_user
from app.api.view.city_list_view import router as city_list
api = APIRouter()

api.include_router(health_router)
api.include_router(card_router)
api.include_router(city_list)
api.include_router(auth_user)
