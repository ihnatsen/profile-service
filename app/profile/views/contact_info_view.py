from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.deps import get_db
from app.profile.schemas.contact_info.request import ContactInfoRequest
from app.profile.schemas.contact_info.response import ContactInfoResponse
from app.profile.services.contact_info_service import check_contact_info_uniqueness

router = APIRouter(prefix="/registration")


@router.post(
    "/contact-info",
    response_model=ContactInfoResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_contact_info(
    payload: ContactInfoRequest, session: AsyncSession = Depends(get_db)
):
    await check_contact_info_uniqueness(session, payload.email, payload.phone)
    return ContactInfoResponse(valid=True)
