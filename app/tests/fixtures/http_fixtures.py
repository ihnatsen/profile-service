from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import Request
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def async_client():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client


@pytest.fixture
def mock_http_response():
    def _make(data, status_code=200):
        resp = AsyncMock()
        resp.json = MagicMock(return_value=data)
        resp.status_code = status_code
        resp.raise_for_status = MagicMock()
        return resp

    return _make


@pytest.fixture
def mock_response():
    def _make(data, status_code=200):
        resp = AsyncMock()
        resp.json = MagicMock(return_value=data)
        resp.status_code = status_code
        resp.raise_for_status = MagicMock()
        return resp

    return _make


@pytest.fixture
def mock_request():
    def _create(path: str, method: str = "POST"):
        return Request(
            {
                "type": "http",
                "method": method,
                "path": path,
                "headers": [],
            }
        )

    return _create


class FakeApp:
    def __init__(self):
        self.handlers = {}

    def exception_handler(self, exc_class):
        def decorator(func):
            self.handlers[exc_class] = func
            return func

        return decorator


@pytest.fixture
def exception_handlers():
    fake_app = FakeApp()
    from app.core.error_handling.exception_handler import register_exception_handlers

    register_exception_handlers(fake_app)
    return fake_app.handlers
