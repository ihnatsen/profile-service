from fastapi import APIRouter, Depends, HTTPException, Query
from uuid import UUID

from app.internal.profile_exception import UserNotFoundException
from app.internal.profile_schemas import (
    UserIdResponse,
    ListUserDetailsResponse,
)
from app.internal.profile_service import InternalService
from app.core.db.deps import get_db

router = APIRouter(prefix="/internal", tags=["Internal endpoints for api-gateway aggregator"])


@router.get("/users/by_cognito_sub", response_model=UserIdResponse)
async def get_user_id_by_cognito_sub(
    cognito_sub: str, db=Depends(get_db)
) -> UserIdResponse:
    service = InternalService(db)
    try:
        user_id = await service.get_user_id_by_cognito_sub(cognito_sub)
    except UserNotFoundException:
        raise HTTPException(status_code=404, detail="User not found")
    return UserIdResponse(user_id=user_id)


@router.get("/users/by_id", response_model=ListUserDetailsResponse)
async def get_users_details_by_id(
    user_id: list[UUID] = Query(...), db=Depends(get_db)
) -> ListUserDetailsResponse:
    service = InternalService(db)
    users = await service.get_users_details_by_id(user_id)
    return users
