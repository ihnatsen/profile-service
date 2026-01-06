from fastapi import APIRouter
from app.api.user.routes import router as user_routes

router = APIRouter(prefix="/auth", tags=["User"])


router.include_router(user_routes)
