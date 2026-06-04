"""Unit tests for ProductService and get_current_user dependency."""

from unittest.mock import AsyncMock, patch

import pytest
from botocore.exceptions import ClientError  # type: ignore
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.api.helper.dependencies import CurrentUser, get_current_user
from app.api.schemas.product_schemas import ProductsResponse
from app.api.services.card_service import ProductService


# ---------------------------------------------------------------------------
# ProductService.get_products
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_products_returns_all_products(
    mock_response, mock_http_client, mock_settings,
    mock_account, mock_card, mock_deposit, mock_loan,
):
    """All four services respond — full ProductsResponse returned."""
    client = mock_http_client(
        mock_response([mock_account]),
        mock_response([mock_card]),
        mock_response([mock_deposit]),
        mock_response([mock_loan]),
    )

    with (
        patch("app.api.services.card_service.httpx.AsyncClient", return_value=client),
        patch("app.api.services.card_service.settings", mock_settings()),
    ):
        result = await ProductService.get_products("test-token")

    assert isinstance(result, ProductsResponse)
    assert len(result.accounts) == 1
    assert len(result.cards) == 1
    assert len(result.deposits) == 1
    assert len(result.loans) == 1


@pytest.mark.asyncio
async def test_get_products_returns_empty_when_urls_not_configured(mock_settings):
    """No service URLs configured — all lists are empty, no HTTP calls made."""
    with patch("app.api.services.card_service.settings", mock_settings(
        accounts_url=None,
        cards_url=None,
        processing_center_url=None,
    )):
        result = await ProductService.get_products("test-token")

    assert result == ProductsResponse()


@pytest.mark.asyncio
async def test_get_products_bearer_token_forwarded_to_services(
    mock_response, mock_http_client, mock_settings,
    mock_account, mock_card, mock_deposit, mock_loan,
):
    """The access token is forwarded as Authorization header to downstream services."""
    client = mock_http_client(
        mock_response([mock_account]),
        mock_response([mock_card]),
        mock_response([mock_deposit]),
        mock_response([mock_loan]),
    )

    with (
        patch("app.api.services.card_service.httpx.AsyncClient", return_value=client),
        patch("app.api.services.card_service.settings", mock_settings()),
    ):
        await ProductService.get_products("my-secret-token")

    for call in client.get.call_args_list:
        assert call.kwargs["headers"]["Authorization"] == "Bearer my-secret-token"


@pytest.mark.asyncio
async def test_get_products_graceful_degradation_when_one_service_fails(
    mock_response, mock_http_client, mock_settings,
    mock_account, mock_deposit, mock_loan,
):
    """One service raises — other products still returned, failed one is empty list."""
    client = mock_http_client(
        mock_response([mock_account]),
        Exception("cards service down"),
        mock_response([mock_deposit]),
        mock_response([mock_loan]),
    )

    with (
        patch("app.api.services.card_service.httpx.AsyncClient", return_value=client),
        patch("app.api.services.card_service.settings", mock_settings()),
    ):
        result = await ProductService.get_products("test-token")

    assert len(result.accounts) == 1
    assert result.cards == []
    assert len(result.deposits) == 1
    assert len(result.loans) == 1


# ---------------------------------------------------------------------------
# ProductService._fetch_accounts
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_fetch_accounts_returns_empty_when_no_url():
    with patch("app.api.services.card_service.settings") as s:
        s.accounts_url = None
        result = await ProductService._fetch_accounts(AsyncMock(), {})

    assert result == []


@pytest.mark.asyncio
async def test_fetch_accounts_success(mock_response, mock_account):
    client = AsyncMock()
    client.get = AsyncMock(return_value=mock_response([mock_account]))

    with patch("app.api.services.card_service.settings") as s:
        s.accounts_url = "http://accounts/"
        result = await ProductService._fetch_accounts(client, {})

    assert len(result) == 1
    assert result[0].currency == "EUR"
    assert result[0].last_digits == "7105"


@pytest.mark.asyncio
async def test_fetch_accounts_returns_empty_on_error():
    client = AsyncMock()
    client.get = AsyncMock(side_effect=Exception("connection error"))

    with patch("app.api.services.card_service.settings") as s:
        s.accounts_url = "http://accounts/"
        result = await ProductService._fetch_accounts(client, {})

    assert result == []


# ---------------------------------------------------------------------------
# ProductService._fetch_cards
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_fetch_cards_returns_empty_when_no_url():
    with patch("app.api.services.card_service.settings") as s:
        s.cards_url = None
        result = await ProductService._fetch_cards(AsyncMock(), {})

    assert result == []


@pytest.mark.asyncio
async def test_fetch_cards_success(mock_response, mock_card):
    client = AsyncMock()
    client.get = AsyncMock(return_value=mock_response([mock_card]))

    with patch("app.api.services.card_service.settings") as s:
        s.cards_url = "http://cards/"
        result = await ProductService._fetch_cards(client, {})

    assert len(result) == 1
    assert result[0].card_type.value == "premium"
    assert result[0].expiry_date == "07/26"


@pytest.mark.asyncio
async def test_fetch_cards_returns_empty_on_error():
    client = AsyncMock()
    client.get = AsyncMock(side_effect=Exception("timeout"))

    with patch("app.api.services.card_service.settings") as s:
        s.cards_url = "http://cards/"
        result = await ProductService._fetch_cards(client, {})

    assert result == []


# ---------------------------------------------------------------------------
# ProductService._fetch_deposits
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_fetch_deposits_returns_empty_when_no_url():
    with patch("app.api.services.card_service.settings") as s:
        s.processing_center_url = None
        result = await ProductService._fetch_deposits(AsyncMock(), {})

    assert result == []


@pytest.mark.asyncio
async def test_fetch_deposits_success(mock_response, mock_deposit):
    client = AsyncMock()
    client.get = AsyncMock(return_value=mock_response([mock_deposit]))

    with patch("app.api.services.card_service.settings") as s:
        s.processing_center_url = "http://processing/"
        result = await ProductService._fetch_deposits(client, {})

    assert len(result) == 1
    assert result[0].name == "For house"
    assert result[0].currency == "EUR"


@pytest.mark.asyncio
async def test_fetch_deposits_url_joined_correctly_with_trailing_slash(mock_response):
    """Base URL with trailing slash → correct deposits URL."""
    client = AsyncMock()
    client.get = AsyncMock(return_value=mock_response([]))

    with patch("app.api.services.card_service.settings") as s:
        s.processing_center_url = "http://processing/"
        await ProductService._fetch_deposits(client, {})

    assert client.get.call_args[0][0] == "http://processing/deposits"


@pytest.mark.asyncio
async def test_fetch_deposits_url_joined_correctly_without_trailing_slash(mock_response):
    """Base URL without trailing slash → correct deposits URL."""
    client = AsyncMock()
    client.get = AsyncMock(return_value=mock_response([]))

    with patch("app.api.services.card_service.settings") as s:
        s.processing_center_url = "http://processing"
        await ProductService._fetch_deposits(client, {})

    assert client.get.call_args[0][0] == "http://processing/deposits"


@pytest.mark.asyncio
async def test_fetch_deposits_returns_empty_on_error():
    client = AsyncMock()
    client.get = AsyncMock(side_effect=Exception("service error"))

    with patch("app.api.services.card_service.settings") as s:
        s.processing_center_url = "http://processing/"
        result = await ProductService._fetch_deposits(client, {})

    assert result == []


# ---------------------------------------------------------------------------
# ProductService._fetch_loans
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_fetch_loans_returns_empty_when_no_url():
    with patch("app.api.services.card_service.settings") as s:
        s.processing_center_url = None
        result = await ProductService._fetch_loans(AsyncMock(), {})

    assert result == []


@pytest.mark.asyncio
async def test_fetch_loans_success(mock_response, mock_loan):
    client = AsyncMock()
    client.get = AsyncMock(return_value=mock_response([mock_loan]))

    with patch("app.api.services.card_service.settings") as s:
        s.processing_center_url = "http://processing/"
        result = await ProductService._fetch_loans(client, {})

    assert len(result) == 1
    assert result[0].loan_type.value == "consumer_loan"
    assert result[0].period_months == 12


@pytest.mark.asyncio
async def test_fetch_loans_url_joined_correctly_with_trailing_slash(mock_response):
    client = AsyncMock()
    client.get = AsyncMock(return_value=mock_response([]))

    with patch("app.api.services.card_service.settings") as s:
        s.processing_center_url = "http://processing/"
        await ProductService._fetch_loans(client, {})

    assert client.get.call_args[0][0] == "http://processing/loans"


@pytest.mark.asyncio
async def test_fetch_loans_url_joined_correctly_without_trailing_slash(mock_response):
    client = AsyncMock()
    client.get = AsyncMock(return_value=mock_response([]))

    with patch("app.api.services.card_service.settings") as s:
        s.processing_center_url = "http://processing"
        await ProductService._fetch_loans(client, {})

    assert client.get.call_args[0][0] == "http://processing/loans"


@pytest.mark.asyncio
async def test_fetch_loans_returns_empty_on_error():
    client = AsyncMock()
    client.get = AsyncMock(side_effect=Exception("service error"))

    with patch("app.api.services.card_service.settings") as s:
        s.processing_center_url = "http://processing/"
        result = await ProductService._fetch_loans(client, {})

    assert result == []


# ---------------------------------------------------------------------------
# get_current_user dependency
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_current_user_valid_token():
    with patch(
        "app.api.helper.dependencies.get_user_async",
        AsyncMock(return_value={"Username": "user@example.com"}),
    ):
        result = await get_current_user(
            HTTPAuthorizationCredentials(scheme="Bearer", credentials="valid-token"),
            authorization=None,
        )

    assert isinstance(result, CurrentUser)
    assert result.email == "user@example.com"
    assert result.access_token == "valid-token"


@pytest.mark.asyncio
async def test_get_current_user_missing_header_returns_401():
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(None, authorization=None)

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_invalid_format_returns_401():
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(None, authorization="InvalidFormat token")

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_accepts_lowercase_bearer_header():
    with patch(
        "app.api.helper.dependencies.get_user_async",
        AsyncMock(return_value={"Username": "user@example.com"}),
    ):
        result = await get_current_user(None, authorization="bearer valid-token")

    assert result.access_token == "valid-token"


@pytest.mark.asyncio
async def test_get_current_user_strips_double_bearer_prefix():
    with patch(
        "app.api.helper.dependencies.get_user_async",
        AsyncMock(return_value={"Username": "user@example.com"}),
    ):
        result = await get_current_user(
            HTTPAuthorizationCredentials(
                scheme="Bearer", credentials="Bearer valid-token"
            ),
            authorization=None,
        )

    assert result.access_token == "valid-token"


@pytest.mark.asyncio
async def test_get_current_user_accepts_raw_jwt_header():
    with patch(
        "app.api.helper.dependencies.get_user_async",
        AsyncMock(return_value={"Username": "user@example.com"}),
    ):
        jwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.sig"
        result = await get_current_user(None, authorization=jwt)

    assert result.access_token == jwt


@pytest.mark.asyncio
async def test_get_current_user_cognito_error_returns_401():
    error_response = {"Error": {"Code": "NotAuthorizedException", "Message": "Invalid"}}

    with (
        patch(
            "app.api.helper.dependencies.get_user_async",
            AsyncMock(side_effect=ClientError(error_response, "GetUser")),
        ),
        pytest.raises(HTTPException) as exc_info,
    ):
        await get_current_user(
            HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad-token"),
            authorization=None,
        )

    assert exc_info.value.status_code == 401
