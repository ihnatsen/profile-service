from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.core.db.deps import get_db
from app.accounts.schemas import AccountListResponse
from app.accounts.service import account_service

router = APIRouter(prefix="/accounts", tags=["Accounts"])


@router.get(
    "/{user_id}",
    response_model=AccountListResponse,
    status_code=status.HTTP_200_OK,
)
async def get_accounts(
    user_id: UUID,
    limit: int = Query(10, ge=1, le=50),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    return await account_service.get_accounts(
        db=db,
        user_id=user_id,
        limit=limit,
        offset=offset,
    )
