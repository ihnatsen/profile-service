from uuid import UUID

from fastapi import HTTPException, status

from app.api.helper.dependencies import CurrentUser, get_current_user
from app.core.db.database import async_session_local
from app.otp.schemas.request import (
    AccountClosureOTPGenerateRequest,
    AccountClosureOTPValidateRequest,
)
from app.profile.models.user import User
from app.profile.services.user_repository_service import user_repository


async def get_account_closure_context(
    *,
    body: AccountClosureOTPGenerateRequest | AccountClosureOTPValidateRequest,
    authorization: str | None,
) -> tuple[CurrentUser, User, UUID, str]:
    current_user = await get_current_user(credentials=None, authorization=authorization)
    async with async_session_local() as db:
        user = await user_repository.find_by_cognito_sub(db, current_user.cognito_sub)
        if user is None:
            user = await user_repository.find_by_email(db, current_user.email)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user profile was not found",
        )
    account_id = body.account_id
    storage_identifier = f"ACCOUNT_CLOSURE:{user.id}:{account_id}"
    return current_user, user, account_id, storage_identifier
