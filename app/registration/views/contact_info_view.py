from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from app.registration.schemas.contact_info.request import ContactInfoRequest
from app.registration.schemas.contact_info.response import ContactValidationResponse
from app.registration.services.validation_service import ValidationService
from app.registration.models.repository import UserRepository, FakeUserRepo
from app.registration.exceptions import ValidationError
from app.core.enums.contact_enum import ErrorCode


router = APIRouter(prefix="/registration", tags=["Registration"])

_user_repo: UserRepository = FakeUserRepo()
_validation_service = ValidationService(_user_repo)


@router.post(
    "/contact-info",
    response_model=ContactValidationResponse,
)
async def submit_contact_info(contact: ContactInfoRequest):
    try:
        await _validation_service.validate_contact(
            contact.email,
            contact.phone,
        )
    except ValidationError as exc:
        status_code = (
            status.HTTP_409_CONFLICT
            if exc.code == ErrorCode.ROW_ALREADY_EXISTS
            else status.HTTP_400_BAD_REQUEST
        )
        return JSONResponse(
            status_code=status_code,
            content={
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            },
        )

    return ContactValidationResponse(valid=True)
