from app.core.openapi import GATEWAY_BEARER_SCHEME, _align_bearer_security


def test_align_bearer_security_renames_scheme_and_operation_refs():
    schema = {
        "components": {
            "securitySchemes": {
                "HTTPBearer": {"type": "http", "scheme": "bearer"},
            }
        },
        "paths": {
            "/products/": {
                "get": {
                    "security": [{"HTTPBearer": []}],
                }
            }
        },
    }

    _align_bearer_security(schema)

    assert "HTTPBearer" not in schema["components"]["securitySchemes"]
    assert schema["components"]["securitySchemes"][GATEWAY_BEARER_SCHEME]
    assert schema["paths"]["/products/"]["get"]["security"] == [
        {GATEWAY_BEARER_SCHEME: []}
    ]
