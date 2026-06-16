from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.accounts.schemas import (
    AccountListResponse,
    AccountResponse,
)
from app.services.accounts.service import AccountService
from app.tests.factories.factories import AccountFactory

service = AccountService()


@pytest.mark.asyncio
async def test_get_accounts_returns_accounts():
    mock_account = AccountFactory.build(
        name="Main Account",
        product_name="Savings",
        status="ACTIVE",
        account_number="1234567890",
        balance=Decimal("1500.50"),
        currency="USD",
    )

    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [mock_account]

    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars

    mock_db = AsyncMock()
    mock_db.execute.return_value = mock_result

    response = await service.get_accounts(
        db=mock_db,
        user_id=1,
        limit=10,
        offset=0,
    )

    assert isinstance(response, AccountListResponse)
    assert len(response.accounts) == 1

    account = response.accounts[0]

    assert account.accountName == "Main Account"
    assert account.productName == "Savings"
    assert account.status == "ACTIVE"
    assert account.accountNumber == "****7890"
    assert account.availableFunds == Decimal("1500.50")
    assert account.currency == "USD"


@pytest.mark.asyncio
async def test_get_accounts_returns_empty_list():
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = []

    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars

    mock_db = AsyncMock()
    mock_db.execute.return_value = mock_result

    response = await service.get_accounts(
        db=mock_db,
        user_id=999,
        limit=10,
        offset=0,
    )

    assert response.accounts == []


def test_mask_account_number():
    result = service._mask_account_number("1234567890")

    assert result == "****7890"


def test_mask_account_number_short_number():
    result = service._mask_account_number("1234")

    assert result == "****1234"


def test_account_response_schema():
    schema = AccountResponse(
        accountName="Main",
        productName="Savings",
        status="ACTIVE",
        accountNumber="****7890",
        availableFunds=100.50,
        currency="USD",
    )

    assert schema.accountName == "Main"
    assert schema.currency == "USD"


def test_account_list_response_schema():
    response = AccountListResponse(
        accounts=[
            AccountResponse(
                accountName="Main",
                productName="Savings",
                status="ACTIVE",
                accountNumber="****7890",
                availableFunds=100,
                currency="USD",
            )
        ]
    )

    assert len(response.accounts) == 1


def test_account_model_fields():
    account = AccountFactory.build(
        user_id=1,
        name="Main",
        product_name="Savings",
        status="ACTIVE",
        account_number="1234567890",
        balance=1000,
        currency="USD",
    )

    assert account.user_id == 1
    assert account.name == "Main"
    assert account.currency == "USD"
