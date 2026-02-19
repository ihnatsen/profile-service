from fastapi import APIRouter
from app.profile.views.contact_info_view import router as contact_info_router
from app.profile.views.profile_agreement_view import router as profile_agreement_router
from app.profile.views.personal_info_view import router as personal_info_router
from app.profile.views.address_info_view import router as address_info_view



router = APIRouter(prefix="/profile", tags=["Profile"])

router.include_router(contact_info_router)
router.include_router(profile_agreement_router)
router.include_router(personal_info_router)
router.include_router(address_info_view)
