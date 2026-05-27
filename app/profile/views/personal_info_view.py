from fastapi import APIRouter, status
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handling.error_model import ErrorDetail
from app.core.utils.db_validators import passport_exists
from app.core.error_handling.error_builder import ErrorDetailBuilder
from app.core.db.deps import get_db
from app.profile.schemas.personal_info.request import PersonalInfoRequest
from app.profile.schemas.personal_info.response import PersonalInfoResponse
from app.core.exceptions.custom_exceptions import ConflictException
from app.core.enums.errors import ErrorField, ErrorReason, ErrorCategory


router = APIRouter(prefix="/registration")


def build_passport_conflict_error() -> "ErrorDetail":
    error: ErrorDetail = ErrorDetailBuilder.create(
        ErrorCategory.CONFLICT,
        ErrorField.PASSPORT_ID,
        ErrorReason.ALREADY_EXISTS,
        "User account with this passport ID already exists. Enter another passport ID or log in.",
    )

    error.key = "validation.passportId.conflict"
    return error


@router.post(
    "/personal-info",
    response_model=PersonalInfoResponse,
    status_code=status.HTTP_201_CREATED,
)
async def input_personal_info(
    payload: PersonalInfoRequest,
    session: AsyncSession = Depends(get_db),
):
    if await passport_exists(session, payload.passport_id):
        raise ConflictException(
            details={
                ErrorField.PASSPORT_ID: [build_passport_conflict_error()]
            }
        )

    return PersonalInfoResponse(valid=True)
