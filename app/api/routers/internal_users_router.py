"""Canonical admin user lifecycle (Cognito + RDS). Source of truth """

from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.api.deps.admin_auth import verify_admin_api_key
from app.core.db.deps import get_db
from app.profile.schemas.internal_user_schemas import InternalUserResponse
from app.profile.services.internal_user_service import (
    InternalUserService,
    get_internal_user_service,
)
from app.profile.services.user_delete_service import user_delete_service

router = APIRouter(
    prefix="/internal/users",
    tags=["Internal User Lifecycle"],
    include_in_schema=False,
    dependencies=[Depends(verify_admin_api_key)],
)


@router.delete("/{email}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(email: EmailStr, db: AsyncSession = Depends(get_db)) -> None:
    """Delete user from Cognito then RDS (requires ``X-Admin-Api-Key``).

    This is the supported delete path. Do not delete users in the Cognito
    console for routine operations.
    """
    await user_delete_service.delete_user_by_email(db, str(email))


@router.get(
    "/by-cognito-sub/{cognito_sub}",
    response_model=InternalUserResponse,
    summary="Get internal user by Cognito subject",
    description=(
        "Returns the minimal user information required by trusted "
        "downstream services using a Cognito sub identifier. "
        "This endpoint is intended for internal service-to-service "
        "communication only."
    ),
    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "User was not found.",
        },
    },
)
async def get_user_by_cognito_sub(
    cognito_sub: str,
    service: InternalUserService = Depends(get_internal_user_service),
) -> InternalUserResponse:
    """
    Retrieve minimal user information by Cognito subject.

    Used by trusted backend services after a Cognito user has been
    resolved during authentication.
    """
    return await service.get_by_cognito_sub(cognito_sub)


@router.get(
    "/by-id/{user_id}",
    response_model=InternalUserResponse,
    summary="Get internal user by ID",
    description=(
        "Returns the minimal user information required by trusted "
        "downstream services using the internal user identifier. "
        "This endpoint is intended for internal service-to-service "
        "communication only."
    ),
    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "User was not found.",
        },
    },
)
async def get_user_by_id(
    user_id: UUID,
    service: InternalUserService = Depends(get_internal_user_service),
) -> InternalUserResponse:
    """
    Retrieve minimal user information by internal user identifier.

    Used by trusted backend services to obtain user attributes
    required for business logic.
    """
    return await service.get_by_id(user_id)
