from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.deps import get_db
from app.profile.schemas.profile_agreement import (
    CreateProfileRequest,
    CreateProfileResponse,
)
from app.profile.services.profile_create_service import profile_service
import logging


router = APIRouter()


@router.post(
    "/profile-agreement",
    response_model=CreateProfileResponse,
    status_code=201,
)
async def create_profile(
    data: CreateProfileRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Create temporary user profile with 24-hour password.

    Implements US 1.1.5 Scenario 2: Visitor accepts banking agreement.
    Delegates business logic to ProfileService.

    REST endpoint: POST /profiles (RESTful naming: use nouns, not verbs)

    Args:
        data: Profile creation request with email, phone, and 3 consents
        db: Database session

    Returns:
        Profile creation response with temporary password

    Raises:
        HTTPException 400: Email already registered
        HTTPException 422: Missing required consents (Pydantic validation)
    """
    logger = logging.getLogger(__name__)
    # Log parsed request at DEBUG level (safe in dev). Do not log raw body here.
    logger.debug("create_profile parsed data: %s", data.model_dump())

    # Delegate to service (Pydantic handles validation and conversion)
    result = await profile_service.create_temporary_profile(
        profile_data=data,
        db=db,
    )
    # Set Location header for RESTful resource
    headers = {"Location": f"/profiles/{result.user_id}"}
    return Response(
        content=result.json(),
        status_code=201,
        headers=headers,
        media_type="application/json",
    )
