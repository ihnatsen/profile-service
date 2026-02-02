from fastapi import APIRouter
from app.contact.views.contact_view import router as contact_router

router = APIRouter(prefix="/api", tags=["Contact"])
router.include_router(contact_router)
