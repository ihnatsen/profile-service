import asyncio
from urllib.parse import urljoin

import httpx

from app.api.schemas.product_schemas import (
    AccountResponse,
    CardResponse,
    DepositResponse,
    LoanResponse,
    ProductsResponse,
)
from app.core.config import settings
from app.logger import logger


class ProductService:
    @staticmethod
    async def get_products(access_token: str) -> ProductsResponse:
        headers = {"Authorization": f"Bearer {access_token}"}

        async with httpx.AsyncClient(timeout=10.0) as client:
            results = await asyncio.gather(
                ProductService._fetch_accounts(client, headers),
                ProductService._fetch_cards(client, headers),
                ProductService._fetch_deposits(client, headers),
                ProductService._fetch_loans(client, headers),
                return_exceptions=True,
            )

        accounts, cards, deposits, loans = results

        return ProductsResponse(
            accounts=accounts if isinstance(accounts, list) else [],
            cards=cards if isinstance(cards, list) else [],
            deposits=deposits if isinstance(deposits, list) else [],
            loans=loans if isinstance(loans, list) else [],
        )

    @staticmethod
    async def _fetch_accounts(
        client: httpx.AsyncClient, headers: dict
    ) -> list[AccountResponse]:
        if not settings.accounts_url:
            return []
        try:
            response = await client.get(str(settings.accounts_url), headers=headers)
            response.raise_for_status()
            return [AccountResponse(**item) for item in response.json()]
        except Exception as e:
            logger.warning(f"Failed to fetch accounts: {e}")
            return []

    @staticmethod
    async def _fetch_cards(
        client: httpx.AsyncClient, headers: dict
    ) -> list[CardResponse]:
        if not settings.cards_url:
            return []
        try:
            response = await client.get(str(settings.cards_url), headers=headers)
            response.raise_for_status()
            return [CardResponse(**item) for item in response.json()]
        except Exception as e:
            logger.warning(f"Failed to fetch cards: {e}")
            return []

    @staticmethod
    async def _fetch_deposits(
        client: httpx.AsyncClient, headers: dict
    ) -> list[DepositResponse]:
        if not settings.processing_center_url:
            return []
        try:
            base = str(settings.processing_center_url).rstrip("/") + "/"
            url = urljoin(base, "deposits")
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return [DepositResponse(**item) for item in response.json()]
        except Exception as e:
            logger.warning(f"Failed to fetch deposits: {e}")
            return []

    @staticmethod
    async def _fetch_loans(
        client: httpx.AsyncClient, headers: dict
    ) -> list[LoanResponse]:
        if not settings.processing_center_url:
            return []
        try:
            base = str(settings.processing_center_url).rstrip("/") + "/"
            url = urljoin(base, "loans")
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return [LoanResponse(**item) for item in response.json()]
        except Exception as e:
            logger.warning(f"Failed to fetch loans: {e}")
            return []
