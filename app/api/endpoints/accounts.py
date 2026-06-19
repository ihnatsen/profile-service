from uuid import UUID
import logging

from fastapi import APIRouter, Depends, Query, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.core.db.deps import get_db
from app.accounts.schemas import AccountListResponse
from app.services.accounts.service import account_service

logger = logging.getLogger(__name__)

# IMPORTANT: Use the exact scheme name from the aggregated OpenAPI
# Based on your OpenAPI, it's "profile_service_HTTPBearer"
security = HTTPBearer(scheme_name="profile_service_HTTPBearer")

router = APIRouter(
    prefix="/accounts",
    tags=["Accounts"],
)


@router.get(
    "/{user_id}",
    response_model=AccountListResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Security(security)],  # Tells Swagger to send the token
)
async def get_accounts(
    user_id: UUID,
    limit: int = Query(10, ge=1, le=50),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Security(security),  # Validates token
):
    logger.info(f"🔍 accounts endpoint called with user_id: {user_id}")
    if credentials:
        logger.info(f"✅ Token received: {credentials.credentials[:20]}...")
    
    result = await account_service.get_accounts(
        db=db,
        user_id=user_id,
        limit=limit,
        offset=offset,
    )
    logger.info(f"📤 Returning {len(result.accounts)} accounts")
    return result