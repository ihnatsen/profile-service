"""
Unit tests for exception_handler.py
"""

from unittest.mock import MagicMock

from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

from app.core.error_handling.exception_handler import register_exception_handlers
from app.core.exceptions.custom_exceptions import ValidationException


def _make_app():
    """Create a FastAPI app with all exception handlers registered."""
    app = FastAPI()
    register_exception_handlers(app)
    return app


def _make_request(path: str = "/test"):
    """Create a mocked Request object pointing to the given path."""
    request = MagicMock(spec=Request)
    request.url = MagicMock()
    request.url.path = path
    return request


def test_app_exception_handler_returns_response():
    """Should return 400 or 422 when a ValidationException is raised."""
    app = _make_app()

    @app.get("/test-app-exception")
    async def raise_app_exception():
        raise ValidationException(details={"email": []})

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/test-app-exception")
    assert response.status_code in (400, 422)


def test_http_exception_handler_plain_detail():
    """Should return the plain detail string for a standard HTTPException."""
    app = _make_app()

    @app.get("/test-http")
    async def raise_http():
        raise HTTPException(status_code=404, detail="Not found")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/test-http")
    assert response.status_code == 404
    assert response.json()["detail"] == "Not found"


def test_http_exception_handler_structured_detail_on_address_path():
    """Should return the structured error body for requests to the address path."""
    app = _make_app()

    @app.get("/registration/address")
    async def raise_structured():
        raise HTTPException(
            status_code=422,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation failed",
                "details": {
                    "postalCode": {
                        "key": "validation.postalCode.format",
                        "message": "Wrong format",
                    }
                },
            },
        )

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/registration/address")
    assert response.status_code == 422
    data = response.json()
    assert data["code"] == "VALIDATION_ERROR"


def test_http_exception_handler_non_address_path_returns_detail():
    """Should wrap the structured detail under 'detail' for non-address paths."""
    app = _make_app()

    @app.get("/other/path")
    async def raise_http():
        raise HTTPException(
            status_code=422,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation failed",
                "details": {},
            },
        )

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/other/path")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "VALIDATION_ERROR"


def test_validation_exception_handler_field_validation_error():
    """Should return 400 or 422 when a field validator raises a ValidationErrorCollector error."""
    app = _make_app()

    from pydantic import BaseModel, field_validator

    class TestSchema(BaseModel):
        name: str

        @field_validator("name")
        @classmethod
        def validate_name(cls, v):
            from app.core.enums.errors import ErrorReason
            from app.core.error_handling.error_collector import ValidationErrorCollector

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
    """Should return 400 or 422 when Pydantic receives a value of the wrong type."""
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
    """Should return 400 or 422 for field validation errors on the address registration path."""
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
    """Should return 400 or 422 when a required field is absent from the request body."""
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
    """Should return 400 or 422 when the request body is not valid JSON."""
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


