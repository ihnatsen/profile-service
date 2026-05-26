"""Types for Cognito + RDS user lifecycle orchestration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CognitoUserCreated:
    """Result of AdminCreateUser in Cognito."""

    temporary_password: str
    cognito_sub: str
