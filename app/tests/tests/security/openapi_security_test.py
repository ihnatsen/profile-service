from app.core.openapi import (
    _LEGACY_BEARER_SCHEME,
    GATEWAY_BEARER_SCHEME,
    _align_bearer_security,
)


def test_align_bearer_security_points_operations_at_gateway_scheme():
    schema = {
        "components": {
            "securitySchemes": {
                _LEGACY_BEARER_SCHEME: {"type": "http", "scheme": "bearer"},
            }
        },
        "paths": {
            "/products/": {
                "get": {
                    "security": [{_LEGACY_BEARER_SCHEME: []}],
                }
            }
        },
    }

    _align_bearer_security(schema)

    assert _LEGACY_BEARER_SCHEME in schema["components"]["securitySchemes"]
    assert schema["paths"]["/products/"]["get"]["security"] == [
        {GATEWAY_BEARER_SCHEME: []}
    ]
    assert GATEWAY_BEARER_SCHEME in schema["components"]["securitySchemes"]
