from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.deps import get_db
from app.registration.schemas.profile_agreement import (
    CreateProfileRequest,
    CreateProfileResponse,
)
from app.registration.services.profile_create_service import profile_service


router = APIRouter(prefix="/registration", tags=["Registration"])

@router.post("/profile-agreement", response_model=CreateProfileResponse)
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
    # Delegate to service (Pydantic handles validation and conversion)
    return await profile_service.create_temporary_profile(
        profile_data=data,
        db=db,
    )

