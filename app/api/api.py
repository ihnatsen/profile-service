from fastapi import APIRouter
from app.api.routers.auth_router import router as auth_user
from app.api.endpoints import (
    personal_info
)

api_router = APIRouter(prefix="/api")

api_router.include_router(auth_user)
api_router.include_router(personal_info.router)
api = APIRouter()

api.include_router(personal_info.router)
