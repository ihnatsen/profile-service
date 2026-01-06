import re
from app.api.user.schemas import ValidatePassword

from typing import List


class PasswordValidationError(Exception):
    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__(", ".join(errors))


def validate_password(password: str, validation: ValidatePassword) -> bool:

    errors = []

    if len(password) < validation.min_length:
        errors.append(
            f"Password must be at least {validation.min_length} characters long."
        )

    if len(password) > validation.max_length:
        errors.append(
            f"Password must be at most {validation.max_length} charactesr long "
        )

    if validation.require_uppercase and not re.search(r"[A-Z]", password):
        errors.append("Password must contain at least one uppercase letter.")

    if validation.require_lowercase and not re.search(r"[a-z]", password):
        errors.append("Password must contain at least one lowercase letter.")

    if validation.require_number and not re.search(r"\d", password):
        errors.append("Password must contain at least one number.")

    if validation.require_symbol and not re.search(
        r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", password
    ):
        errors.append("Password must contain at least one symbol.")

    if not all(ord(c) < 128 for c in password):
        errors.append("Password contains unsupported characters (non-ASCII).")

    if errors:
        raise PasswordValidationError(errors)

    return True


validation = ValidatePassword(
    min_length=8,
    max_length=20,
    require_uppercase=True,
    require_lowercase=True,
    require_number=True,
    require_symbol=True,
)
