from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.deps import get_db
from app.db.schemas.profile_schemas import (
    CreateProfileRequest,
    CreateProfileResponse,
)
from app.services.profile_service import profile_service

router = APIRouter()


@router.post("/profiles", response_model=CreateProfileResponse)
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
    # Convert Pydantic models to dict for service layer
    consents_data = [{"consent_type": c.consent_type.value} for c in data.consents]

    # Delegate to service
    result = await profile_service.create_temporary_profile(
        email=data.email,
        phone=data.phone,
        consents=consents_data,
        db=db,
    )

    return CreateProfileResponse(**result)
