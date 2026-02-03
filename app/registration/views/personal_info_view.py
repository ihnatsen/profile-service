from fastapi import APIRouter, status
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.utils.db_validators import passport_exists
from app.core.error_handling.error_builder import ErrorDetailBuilder
from app.core.db.deps import get_db
from app.registration.schemas.personal_info.profile_schemas import PersonalCreate, PersonalRead
from app.core.exceptions.custom_exceptions import ConflictException
from app.core.enums.errors import ErrorField, ErrorReason, ErrorCategory


router = APIRouter(prefix="/registration", tags=["Registration"])

@router.post("/personal-info", response_model=PersonalRead, status_code=status.HTTP_201_CREATED)
async def input_personal_info(
    payload: PersonalCreate,
    session: AsyncSession = Depends(get_db),
):
    if await passport_exists(session, payload.passport_id):
        raise ConflictException(details={
            ErrorField.PASSPORT_ID:[
                ErrorDetailBuilder.create(
                    ErrorCategory.CONFLICT,
                    ErrorField.PASSPORT_ID,
                    ErrorReason.ALREADY_EXISTS,
                    "User account with this passport ID already exists. Enter another passport ID or log in"
                )
            ]
        })

    return PersonalRead(**payload.model_dump())
