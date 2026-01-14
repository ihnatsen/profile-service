import secrets
import string
from datetime import datetime, timedelta, timezone
from app.api.user.validators import validate_password, validation
from app.core.constatns import (
    MAX_PASSWORD_ADDITIONAL_LENGTH,
    MIN_PASSWORD_LENGTH
)
import hmac
import hashlib
import base64


async def generate_password() -> str:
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


# Creating an expire date for the generated password
now = datetime.now()
tomorrow = now + timedelta(hours=24)

# expire_date = tomorrow.strftime("%Y-%m-%m %H:%M:%S")
expires_at = (datetime.now(timezone.utc) + timedelta(hours=24)).strftime(
    "%Y-%m-%d %H:%M UTC"
)
