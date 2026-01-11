from fastapi import APIRouter, status
from fastapi import Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.services.registration_service import passport_exists
from app.db.deps import get_db
from app.db.schemas.profile_schemas import PersonalCreate, PersonalRead

router = APIRouter(prefix="/registration", tags=["Registration"])

@router.post("/personal", response_model=PersonalRead, status_code=status.HTTP_201_CREATED)
async def input_personal_info(
    payload: PersonalCreate,
    session: AsyncSession = Depends(get_db),
):
    if await passport_exists(session, payload.passport_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this Passport ID already exists",
        )

    return PersonalRead(**payload.model_dump())
