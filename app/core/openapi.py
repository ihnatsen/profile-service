"""OpenAPI helpers for API-gateway aggregated Swagger (dev/stage)."""

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

# Dev gateway prefixes each service's HTTPBearer scheme (e.g. profile_service_HTTPBearer)
# but may leave operation security as HTTPBearer. Emit the prefixed name up front.
GATEWAY_BEARER_SCHEME = "profile_service_HTTPBearer"
_LEGACY_BEARER_SCHEME = "HTTPBearer"


def _align_bearer_security(schema: dict) -> None:
    schemes = schema.get("components", {}).get("securitySchemes", {})
    if _LEGACY_BEARER_SCHEME in schemes and GATEWAY_BEARER_SCHEME not in schemes:
        schemes[GATEWAY_BEARER_SCHEME] = schemes.pop(_LEGACY_BEARER_SCHEME)

    for path_item in schema.get("paths", {}).values():
        for operation in path_item.values():
            if not isinstance(operation, dict):
                continue
            security = operation.get("security")
            if not security:
                continue
            operation["security"] = [
                {
                    (GATEWAY_BEARER_SCHEME if name == _LEGACY_BEARER_SCHEME else name): scopes
                    for name, scopes in requirement.items()
                }
                for requirement in security
            ]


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
