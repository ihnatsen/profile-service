from fastapi import APIRouter
from app.api.routers.user_router import router as auth_user

api_router = APIRouter()

api_router.include_router(auth_user, prefix="/auth")
