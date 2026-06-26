from fastapi import APIRouter

from app.auth.views.password_view import router as password_router

router = APIRouter(tags=["Authentication"])
router.include_router(password_router)
