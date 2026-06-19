import asyncio
import secrets
import string
import hmac
import hashlib
import base64

from passlib.context import CryptContext
from app.core.validators.user import validate_password
from app.core.constants import MAX_PASSWORD_ADDITIONAL_LENGTH, MIN_PASSWORD_LENGTH


# Allowed special characters (must match PASSWORD_REGEX)
SPECIAL_CHARS = r":@!$?*()[]{}';:/<>,._-"


async def generate_auth_password() -> str:
    """
    Generate a secure temporary password that always
    satisfies PASSWORD_REGEX validation.
    """

    length = secrets.randbelow(MAX_PASSWORD_ADDITIONAL_LENGTH) + MIN_PASSWORD_LENGTH

    # Guarantee required character types
    password = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice(SPECIAL_CHARS),
    ]

    all_chars = string.ascii_letters + string.digits + SPECIAL_CHARS

    # Fill remaining length
    password += [secrets.choice(all_chars) for _ in range(length - 4)]

    # Shuffle securely
    secrets.SystemRandom().shuffle(password)

    password_str = "".join(password)

    # Validate (synchronous now)
    validate_password(password_str)

    return password_str


def generate_secret_hash(email: str, client_id: str, client_secret: str) -> str:
    """
    Generate Cognito-compatible secret hash.
    """
    message = email + client_id
    dig = hmac.new(
        client_secret.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256,
    ).digest()

    return base64.b64encode(dig).decode()


# Password context for bcrypt hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def hash_password(password: str) -> str:
    """
    Hash password using bcrypt asynchronously.
    """
    return await asyncio.to_thread(pwd_context.hash, password)
