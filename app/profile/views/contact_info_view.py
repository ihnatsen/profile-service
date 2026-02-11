from fastapi import APIRouter, status
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.profile.schemas.contact_info.request import ContactInfoRequest
from app.profile.schemas.contact_info.response import ContactInfoResponse
from app.core.error_handling.error_builder import ErrorDetailBuilder
from app.core.enums.errors import ErrorReason, ErrorCategory, ErrorField
from app.core.exceptions.custom_exceptions import ConflictException
from app.core.utils.db_validators import email_exists, phone_exists
from app.core.db.deps import get_db


router = APIRouter(prefix= "/registration", tags=["Registration"])


@router.post(
    "/contact-info",
    response_model=ContactInfoResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_contact_info(
    payload: ContactInfoRequest, session: AsyncSession = Depends(get_db)
):
    if await email_exists(session, payload.email):
        raise ConflictException(
            details={
                ErrorField.EMAIL: [
                    ErrorDetailBuilder.create(
                        ErrorCategory.CONFLICT,
                        ErrorField.EMAIL,
                        ErrorReason.ALREADY_EXISTS,
                        "User account with this email already exists. Please enter another email or log in.",
                    )
                ]
            }
        )
    if await phone_exists(session, payload.phone):
        raise ConflictException(
            details={
                ErrorField.PHONE: [
                    ErrorDetailBuilder.create(
                        ErrorCategory.CONFLICT,
                        ErrorField.PHONE,
                        ErrorReason.ALREADY_EXISTS,
                        "User profile with this phone number already exists. Please enter another phone number or log in.",
                    )
                ]
            }
        )

    return ContactInfoResponse(valid=True)
