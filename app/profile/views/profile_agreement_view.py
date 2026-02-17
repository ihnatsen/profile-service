from starlette import status
from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.deps import get_db
from app.profile.schemas.profile_agreement import (
    CreateProfileRequest,
    CreateProfileResponse,
)
from app.profile.services.profile_create_service import profile_service


router = APIRouter(prefix="/registration")


@router.post(
    "/profile-agreement",
    response_model=CreateProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_profile(
    data: CreateProfileRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a temporary user profile and persist temporary credentials.

    Implements US 1.1.5 (Scenario 2) — visitor accepts the banking agreement.
    The endpoint delegates business logic to the ProfileService. It generates and stores a temporary password and
    the provided consents, then returns a 201 Created response with a
    Location header pointing to the created resource.

    Endpoint: POST /profile-agreement

    Args:
        data: CreateProfileRequest (email, phone, consents)
        db: AsyncSession database session

    Returns:
        CreateProfileResponse with information about the created temporary
        profile (no email is sent by this service).

    Raises:
        ConflictException: if a user with the same email already exists.
        ValidationException: if required consents are missing or invalid.
    """
    # Delegate to service (Pydantic handles validation and conversion)
    result = await profile_service.create_temporary_profile(
        profile_data=data,
        db=db,
    )
    # Set Location header for RESTful resource
    headers = {"Location": f"/profiles/{result.user_id}"}
    return Response(
        content=result.json(),
        status_code=status.HTTP_201_CREATED,
        headers=headers,
        media_type="application/json",
    )
