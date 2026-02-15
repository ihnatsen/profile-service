from fastapi import HTTPException
from app.core.utils.password_constants import PASSWORD_REGEX


def validate_password(password: str) -> None:
    if not PASSWORD_REGEX.match(password):
        raise HTTPException(
            status_code=400,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation failed",
                "details": {
                    "password": [{
                        "key": "validation.password.rules",
                        "message": (
                            "Password must be at least 8 characters long, "
                            "include uppercase and lowercase letters, "
                            "a number, and a special character."
                        )
                    }]
                }
            }
        )
