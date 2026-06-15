"""OpenAPI helpers for API-gateway aggregated Swagger (dev/stage)."""

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app.core.config import settings

# Gateway prefixes HTTPBearer in components to profile_service_HTTPBearer but often
# leaves operation security as HTTPBearer. Point operations at the prefixed name only.
GATEWAY_BEARER_SCHEME = "profile_service_HTTPBearer"
_LEGACY_BEARER_SCHEME = "HTTPBearer"


def _align_bearer_security(schema: dict) -> None:
    schemes = schema.get("components", {}).get("securitySchemes", {})
    bearer = schemes.get(_LEGACY_BEARER_SCHEME)
    if bearer is None:
        return

    for path_item in schema.get("paths", {}).values():
        for operation in path_item.values():
            if not isinstance(operation, dict):
                continue
            security = operation.get("security")
            if not security:
                continue
            operation["security"] = [
                {
                    (
                        GATEWAY_BEARER_SCHEME if name == _LEGACY_BEARER_SCHEME else name
                    ): scopes
                    for name, scopes in requirement.items()
                }
                for requirement in security
            ]

    # Local /docs: operation references prefixed name; provide matching scheme definition.
    # On ECS behind gateway, do not duplicate — gateway already creates the prefixed scheme.
    if not settings.api_gateway_aggregated:
        schemes[GATEWAY_BEARER_SCHEME] = bearer


def setup_openapi(app: FastAPI) -> None:
    def custom_openapi() -> dict:
        if app.openapi_schema:
            return app.openapi_schema

        schema = get_openapi(
            title=app.title,
            version=app.version,
            openapi_version=app.openapi_version,
            description=app.description,
            routes=app.routes,
        )
        _align_bearer_security(schema)
        app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = custom_openapi  # type: ignore[method-assign]
