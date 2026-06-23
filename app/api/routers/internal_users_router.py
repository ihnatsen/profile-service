"""Canonical admin user lifecycle (Cognito + RDS). Source of truth """

from fastapi import APIRouter, Depends
from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.api.deps.admin_auth import verify_admin_api_key
from app.core.db.deps import get_db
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
