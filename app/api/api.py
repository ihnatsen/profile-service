from fastapi import APIRouter
from app.api.user.api_router import router as auth_user

api_router = APIRouter(prefix="/api")

api_router.include_router(auth_user)
