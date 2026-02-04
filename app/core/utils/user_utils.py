"""
User utility functions.

Contains password generation and hashing utilities.
Copied from api-gateway US-1.1.6 implementation.
"""

import asyncio
import secrets
import string
import random
from passlib.context import CryptContext


# Password context for bcrypt hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

#TODO:check after 1.1.6 completion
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
    return await asyncio.to_thread(pwd_context.hash, password)
