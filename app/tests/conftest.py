import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest


# ---------------------------------------------------------------------------
# Test data
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_account():
    return {
        "id": str(uuid.uuid4()),
        "account_type": "student_account",
        "nickname": "For a car",
        "currency": "EUR",
        "balance": "175000.00",
        "status": "active",
        "last_digits": "7105",
    }


@pytest.fixture
def mock_card():
    return {
        "id": str(uuid.uuid4()),
        "card_type": "premium",
        "balance": "175000.00",
        "currency": "PLN",
        "last_digits": "7678",
        "expiry_date": "07/26",
        "payment_system": "VISA",
    }


@pytest.fixture
def mock_deposit():
    return {
        "id": str(uuid.uuid4()),
        "name": "For house",
        "status": "active",
        "currency": "EUR",
        "valid_until": "2024-10-25",
        "available_funds": "4094342.00",
    }


@pytest.fixture
def mock_loan():
    return {
        "id": str(uuid.uuid4()),
        "loan_type": "consumer_loan",
        "loan_number": "4830945345164987",
        "status": "active",
        "currency": "PLN",
        "amount": "20000.00",
        "period_months": 12,
        "end_of_term": "2025-04-20",
        "left_to_repay": "13405.00",
    }


# ---------------------------------------------------------------------------
# Mock factories
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_response():
    def _make(data: list) -> MagicMock:
        resp = MagicMock()
        resp.json.return_value = data
        resp.raise_for_status = MagicMock()
        return resp
    return _make


@pytest.fixture
def mock_http_client():
    def _make(*side_effects) -> AsyncMock:
        client = AsyncMock()
        client.get = AsyncMock(side_effect=list(side_effects))
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=False)
        return client
    return _make


@pytest.fixture
def mock_settings():
    def _make(
        accounts_url="http://accounts/",
        cards_url="http://cards/",
        processing_center_url="http://processing/",
    ) -> MagicMock:
        s = MagicMock()
        s.accounts_url = accounts_url
        s.cards_url = cards_url
        s.processing_center_url = processing_center_url
        return s
    return _make
