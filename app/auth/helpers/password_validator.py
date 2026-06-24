from fastapi import HTTPException
from starlette import status

from app.core.utils.password_constants import PASSWORD_REGEX


def validate_password(password: str) -> None:
    if not PASSWORD_REGEX.match(password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation failed",
                "details": {
                    "password": [
                        {
                            "key": "validation.password.rules",
                            "message": (
                                "Password must be at least 6 characters long, "
                                "include uppercase and lowercase letters, "
                                "a number, and a special character."
                            ),
                        }
                    ]
                },
            },
        )
