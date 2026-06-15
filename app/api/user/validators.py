from typing import List

from app.core.utils.password_constants import PASSWORD_REGEX


class PasswordValidationError(Exception):
    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__(", ".join(errors))


def validate_password(password: str) -> bool:
    if not PASSWORD_REGEX.fullmatch(password):
        raise PasswordValidationError(
            [
                "Password must be 6-20 characters, contain at least one uppercase letter, "
                "one lowercase letter, one digit, and one special character: "
                "@ ! $ ? * ( ) [ ] { } ' \" ; : \\ / < > , . _ -"
            ]
        )
    return True
