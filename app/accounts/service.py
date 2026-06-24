from uuid import UUID
import logging

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError

from app.accounts.models import Account
from app.accounts.schemas import (
    AccountListResponse,
    AccountResponse,
)

logger = logging.getLogger(__name__)


class AccountService:
    async def get_accounts(
        self,
        db: AsyncSession,
        user_id: UUID,
        limit: int,
        offset: int,
    ) -> AccountListResponse:
        """
        Get accounts for a user.

        Args:
            db: Database session
            user_id: UUID of the user
            limit: Maximum number of accounts to return
            offset: Number of accounts to skip

        Returns:
            AccountListResponse: List of accounts (empty if none found or error)
        """
        try:
            logger.info(f"🔍 Fetching accounts for user_id: {user_id}")

            result = await db.execute(
                select(Account)
                .where(Account.user_id == user_id)
                .order_by(desc(Account.created_at))
                .limit(limit)
                .offset(offset)
            )

            accounts = list(result.scalars().all())
            logger.info(f"📊 Found {len(accounts)} accounts for user {user_id}")

            return AccountListResponse(
                accounts=[
                    AccountResponse(
                        accountName=str(acc.name),
                        productName=str(acc.product_name),
                        status=str(acc.status),
                        accountNumber=self._mask_account_number(
                            str(acc.account_number)
                        ),
                        availableFunds=float(acc.balance),
                        currency=str(acc.currency),
                    )
                    for acc in accounts
                ]
            )

        except SQLAlchemyError as e:
            logger.error(f"❌ Database error fetching accounts for user {user_id}: {e}", exc_info=True)
            return AccountListResponse(accounts=[])

        except Exception as e:
            logger.error(f"❌ Unexpected error fetching accounts for user {user_id}: {e}", exc_info=True)
            return AccountListResponse(accounts=[])

    @staticmethod
    def _mask_account_number(number: str) -> str:
        """Mask account number showing only last 4 digits."""
        if not number or len(number) < 4:
            return "****"
        return f"****{number[-4:]}"


account_service = AccountService()
