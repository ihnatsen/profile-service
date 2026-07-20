from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from fastapi import HTTPException, status

from app.core.config import settings
from app.core.constants import ACCOUNT_CLOSURE_PURPOSE

TOKEN_ALGORITHM = "HS256"


def create_account_closure_verification_token(
    *, cognito_sub: str, user_id: UUID, account_id: UUID
) -> tuple[str, int]:
    secret = settings.account_closure_token_secret
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Account closure token signing is not configured",
        )

    ttl = settings.account_closure_token_ttl_seconds
    now = datetime.now(UTC)
    payload = {
        "iss": settings.account_closure_token_issuer,
        "aud": settings.account_closure_token_audience,
        "sub": cognito_sub,
        "user_id": str(user_id),
        "account_id": str(account_id),
        "purpose": ACCOUNT_CLOSURE_PURPOSE,
        "iat": now,
        "exp": now + timedelta(seconds=ttl),
        "jti": str(uuid4()),
    }
    return jwt.encode(payload, secret, algorithm=TOKEN_ALGORITHM), ttl
