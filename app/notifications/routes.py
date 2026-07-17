from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.admin_auth import verify_admin_api_key
from app.core.db.deps import get_db
from app.notifications.schemas import AccountClosureRequestedNotification
from app.notifications.service import account_closure_notification_service

router = APIRouter(
    prefix="/notifications",
    tags=["Internal Notifications"],
    include_in_schema=False,
    dependencies=[Depends(verify_admin_api_key)],
)


@router.post("/account-closure-requested", status_code=status.HTTP_202_ACCEPTED)
async def account_closure_requested(
    payload: AccountClosureRequestedNotification,
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        await account_closure_notification_service.send_account_closure_requested_notification(
            db, payload
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
