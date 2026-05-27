from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.models import Account
from app.accounts.schemas import (
    AccountListResponse,
    AccountResponse,
)


class AccountService:
    async def get_accounts(
        self,
        db: AsyncSession,
        user_id: UUID,
        limit: int,
        offset: int,
    ) -> AccountListResponse:
        result = await db.execute(
            select(Account)
            .where(Account.user_id == user_id)
            .order_by(desc(Account.created_at))
            .limit(limit)
            .offset(offset)
        )

        accounts = list(result.scalars().all())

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

    @staticmethod
    def _mask_account_number(number: str) -> str:
        return f"****{number[-4:]}"


account_service = AccountService()
