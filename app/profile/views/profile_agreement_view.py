from starlette import status
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.deps import get_db
from app.profile.schemas.profile_agreement import (
    CreateProfileRequest,
    CreateProfileResponse,
)
from app.services.profile.profile_create_service import profile_service


router = APIRouter(prefix="/auth")


@router.post(
    "/sign-up",
    response_model=CreateProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_profile(
    data: CreateProfileRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create a temporary user profile and persist temporary credentials.

    Implements US 1.1.5 (Scenario 2) — visitor accepts the banking agreement.
    Delegates all business logic to the ProfileService which creates the
    temporary credentials and stores the provided consents. Returns
    a 201 Created with a `CreateProfileResponse` body. This endpoint does
    not send email notifications.

    Endpoint: POST /auth/sign-up

    Args:
        data: CreateProfileRequest
        db: AsyncSession database session (injected via dependency)

    Returns:
        CreateProfileResponse containing the temporary profile information.

        Notes:
                - The service layer is responsible for raising appropriate HTTP
                    errors. Examples include conflict on duplicate user or
                    validation errors raised from deeper layers.
    """
    # Delegate to service (Pydantic handles validation and conversion)
    result = await profile_service.create_temporary_profile(
        profile_data=data,
        db=db,
    )

    # Return the Pydantic response model directly (minimal response).
    return result
