from urllib.parse import urlparse

from app.core.config import settings
from app.logger import logger


def _allowed_prefixes() -> list[str]:
    return [p.strip() for p in settings.redirect_whitelist.split(",") if p.strip()]


def validate_redirect_target(target: str | None) -> str | None:
    """Return the redirect target if it is a safe, whitelisted relative path.

    Used by the sign-in and sign-up flows (US-1.9.4) so a visitor can be sent
    back to the deposit they came from after authenticating. Returns None and
    logs a warning when the target is missing or not allowed, so authentication
    is never blocked by a bad redirect value; the frontend decides how to handle
    a missing target.
    """
    if not target:
        return None

    parsed = urlparse(target)
    # Only relative paths are allowed: reject absolute or scheme-relative URLs
    # so the value can't be used for an open redirect to another host.
    if parsed.scheme or parsed.netloc or not target.startswith("/"):
        logger.warning("Rejected unsafe redirect target: %s", target)
        return None

    for prefix in _allowed_prefixes():
        if parsed.path == prefix or parsed.path.startswith(prefix.rstrip("/") + "/"):
            return target

    logger.warning("Rejected redirect target not in whitelist: %s", target)
    return None
