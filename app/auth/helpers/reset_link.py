from app.core.config import settings


def build_reset_link(token: str) -> str:
    return f"{settings.accounts_url}reset-password?token={token}"