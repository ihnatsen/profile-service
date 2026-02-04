from fastapi import APIRouter
from app.registration.views.contact_info_view import router as contact_info_router
from app.registration.views.profile_agreement_view import router as profile_agreement_router
from app.registration.views.personal_info_view import router as personal_info_router


router = APIRouter(prefix="/registration", tags=["Registration"])

router.include_router(contact_info_router)
router.include_router(profile_agreement_router)
router.include_router(personal_info_router)
