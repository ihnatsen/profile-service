"""
Unit tests for exception_handler.py
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from starlette.testclient import TestClient as StarletteTestClient

from app.core.error_handling.exception_handler import register_exception_handlers
from app.core.exceptions.base_exceptions import AppException, FieldValidationError
from app.core.exceptions.custom_exceptions import ValidationException


# ════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════

def _make_app():
    app = FastAPI()
    register_exception_handlers(app)
    return app


def _make_request(path: str = "/test"):
    request = MagicMock(spec=Request)
    request.url = MagicMock()
    request.url.path = path
    return request


# ════════════════════════════════════════════════
# register_exception_handlers – via TestClient
# ════════════════════════════════════════════════

def test_app_exception_handler_returns_response():
    app = _make_app()

    @app.get("/test-app-exception")
    async def raise_app_exception():
        raise ValidationException(details={"email": []})

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/test-app-exception")
    assert response.status_code in (400, 422)


def test_http_exception_handler_plain_detail():
    app = _make_app()

    @app.get("/test-http")
    async def raise_http():
        raise HTTPException(status_code=404, detail="Not found")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/test-http")
    assert response.status_code == 404
    assert response.json()["detail"] == "Not found"


def test_http_exception_handler_structured_detail_on_address_path():
    app = _make_app()

    @app.get("/registration/address")
    async def raise_structured():
        raise HTTPException(
            status_code=422,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation failed",
                "details": {"postalCode": {"key": "validation.postalCode.format", "message": "Wrong format"}},
            }
        )

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/registration/address")
    assert response.status_code == 422
    data = response.json()
    assert data["code"] == "VALIDATION_ERROR"


def test_http_exception_handler_non_address_path_returns_detail():
    app = _make_app()

    @app.get("/other/path")
    async def raise_http():
        raise HTTPException(
            status_code=422,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation failed",
                "details": {},
            }
        )

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/other/path")
    assert response.status_code == 422


def test_validation_exception_handler_field_validation_error():
    app = _make_app()

    from pydantic import BaseModel, field_validator

    class TestSchema(BaseModel):
        name: str

        @field_validator("name")
        @classmethod
        def validate_name(cls, v):
            from app.core.error_handling.error_collector import ValidationErrorCollector
            from app.core.enums.errors import ErrorReason
            collector = ValidationErrorCollector()
            collector.add_error(reason=ErrorReason.INVALID, message="Invalid name")
            collector.raise_if_errors()
            return v

    @app.post("/test-validation")
    async def endpoint(body: TestSchema):
        return body

    client = TestClient(app, raise_server_exceptions=False)
    response = client.post("/test-validation", json={"name": "bad"})
    assert response.status_code in (400, 422)


def test_validation_exception_handler_standard_pydantic_error():
    app = _make_app()

    from pydantic import BaseModel

    class TestSchema(BaseModel):
        age: int

    @app.post("/test-pydantic")
    async def endpoint(body: TestSchema):
        return body

    client = TestClient(app, raise_server_exceptions=False)
    response = client.post("/test-pydantic", json={"age": "not-a-number"})
    assert response.status_code in (400, 422)


def test_validation_exception_handler_address_path_flat_errors():
    app = _make_app()

    from pydantic import BaseModel, field_validator

    class AddressSchema(BaseModel):
        city: str

        @field_validator("city")
        @classmethod
        def validate_city(cls, v):
            raise ValueError("validation.city")

    @app.post("/registration/address")
    async def endpoint(body: AddressSchema):
        return body

    client = TestClient(app, raise_server_exceptions=False)
    response = client.post("/registration/address", json={"city": "X"})
    assert response.status_code in (400, 422)


def test_validation_exception_handler_missing_required_field():
    app = _make_app()

    from pydantic import BaseModel

    class TestSchema(BaseModel):
        name: str

    @app.post("/test-missing")
    async def endpoint(body: TestSchema):
        return body

    client = TestClient(app, raise_server_exceptions=False)
    response = client.post("/test-missing", json={})
    assert response.status_code in (400, 422)


def test_validation_exception_handler_invalid_json():
    app = _make_app()

    from pydantic import BaseModel

    class TestSchema(BaseModel):
        name: str

    @app.post("/test-json")
    async def endpoint(body: TestSchema):
        return body

    client = TestClient(app, raise_server_exceptions=False)
    response = client.post(
        "/test-json",
        content="not json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code in (400, 422)