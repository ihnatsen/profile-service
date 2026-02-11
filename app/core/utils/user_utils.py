import asyncio
import secrets
import string
import random
from passlib.context import CryptContext
from app.api.user.validators import validate_password, validation
from app.core.constants import MAX_PASSWORD_ADDITIONAL_LENGTH, MIN_PASSWORD_LENGTH
import hmac
import hashlib
import base64


async def generate_auth_password() -> str:
    length = secrets.randbelow(MAX_PASSWORD_ADDITIONAL_LENGTH) + MIN_PASSWORD_LENGTH
    special = r":@!$?*()[]{}';:/<>,._-"

    password = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice(special),
    ]

    all_chars = string.ascii_letters + string.digits + special
    password += [secrets.choice(all_chars) for _ in range(length - 4)]
    secrets.SystemRandom().shuffle(password)
    password_str = str("".join(password))
    # validation of the generated password
    if await validate_password(password_str, validation) is True:
        return password_str
    raise ValueError("Failed to generate password")


# Generating secret hash for authentication
def generate_secret_hash(email, client_id, client_secret):
    message = email + client_id
    dig = hmac.new(
        client_secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256
    ).digest()
    return base64.b64encode(dig).decode()


"""
User utility functions.

Contains password generation and hashing utilities.
Copied from api-gateway US-1.1.6 implementation.
"""
# Password context for bcrypt hashing
# Prefer a KDF that doesn't rely on the bcrypt C backend to avoid
# platform-specific issues during local development. Keep bcrypt as a
# fallback to remain compatible with existing hashes.
pwd_context = CryptContext(
    schemes=["pbkdf2_sha256", "bcrypt_sha256", "bcrypt"], deprecated="auto"
)


def generate_password():
    """
    Generate a secure random password.

    Implements US-1.1.6: Generate temporary password.
    Interface compatible with api-gateway US-1.1.6 implementation.

    Returns:
        Randomly generated password (6-20 characters) containing
        letters, digits and special characters.

    Note:
        Uses secrets module for cryptographically strong randomness.
        Length is randomized between 6-20 characters.
    """
    length = random.randint(6, 20)
    chars = string.ascii_letters + string.digits + r"@!$?*()[]{};:\/<>,._-"
    return "".join(secrets.choice(chars) for i in range(length))


async def hash_password(password: str) -> str:
    """
    Hash password using bcrypt asynchronously.

    Runs CPU-intensive bcrypt hashing in a thread pool to avoid
    blocking the event loop.

    Args:
        password: Plain text password to hash

    Returns:
        Bcrypt hashed password string

    Note:
        Uses asyncio.to_thread() for non-blocking execution.
    """
    try:
        return await asyncio.to_thread(pwd_context.hash, password)
    except ValueError as exc:
        # Some bcrypt implementations raise on passwords longer than 72 bytes.
        # As a safe fallback, truncate to 72 bytes and re-hash. We do this
        # only for hashing (not verification) to ensure we can proceed in
        # development environments where bcrypt behaves differently.
        msg = str(exc)
        if "cannot be longer than 72 bytes" in msg:
            truncated = password.encode("utf-8")[:72].decode("utf-8", "ignore")
            return await asyncio.to_thread(pwd_context.hash, truncated)
        raise
