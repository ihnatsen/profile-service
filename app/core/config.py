from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from pydantic import HttpUrl, computed_field, field_validator
from typing import Optional
from dotenv import load_dotenv

from app.auth.schemas.base import CamelModel
from app.core.constants import ENV_NESTED_MAX_SPLIT

load_dotenv()


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# Redis settings from env
class RedisSettings(CamelModel):
    host: str = "redis"
    port: int = 6379
    db: int = 0
    password: Optional[str] = None
    socket_connect_timeout: int = 1
    socket_timeout: int = 1

    def get_url(self, prod: bool) -> str:
        pwd = f":{self.password}@" if self.password else ""
        scheme = "rediss" if prod else "redis"
        return f"{scheme}://{pwd}{self.host}:{self.port}/{self.db}"

    @field_validator("password", mode="before")
    @classmethod
    def normalize_password(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None

        if not isinstance(value, str):
            return value

        normalized = value.strip()
        if normalized.lower() in {"", "none", "null", "str|none=none"}:
            return None

        return normalized


# Postgres settings from env
class PostgresSettings(CamelModel):
    host: str = "localhost"
    port: int = 5432
    user: str = "postgres"
    password: str = "postgres"
    db: str = "postgres"

    def get_db_link(self) -> str:
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.db}"


# AWS settings from env
class AwsSettings(CamelModel):
    # Common Cognito fields
    region: str
    user_pool_id: str
    user_pool_client_id: str
    user_pool_client_secret: str
    # Optional AWS credentials - some environments provide these as
    # AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY. Keep them optional so
    # they won't cause validation errors if present in the environment.
    access_key_id: Optional[str] = None
    secret_access_key: Optional[str] = None


class AppSettings(BaseSettings):
    redis: RedisSettings
    postgres: PostgresSettings
    aws: AwsSettings
    secret_key: str
    session_expire_seconds: int
    default_email_from: str
    # Contact Us / inquiries
    # Optional per story note: team email configured later.
    customer_service_team_email: Optional[str] = None
    captcha_secret: str = "default_secret"
    prod: bool = False
    debug: bool = True
    # Set true on ECS when OpenAPI is merged by api-dev gateway (Swagger Authorize scheme names).
    api_gateway_aggregated: bool = False
    email_skip_send: bool = False

    accounts_url: Optional[HttpUrl] = None
    cards_url: Optional[HttpUrl] = None
    processing_center_url: Optional[HttpUrl] = None
    profile_service_url: Optional[HttpUrl] = None

    # Admin API (canonical user delete)
    admin_api_secret: str = ""

    # Temporary password settings
    TEMP_PASSWORD_EXPIRE_HOURS: int = 24
    # OTP settings
    OTP_TTL_SECONDS: int = 15 * 60
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = 20
    # reCAPTCHA verification URL (override for testing or alternate providers)
    captcha_verify_url: str = "https://www.google.com/recaptcha/api/siteverify"
    # reCAPTCHA verification timeout (seconds)
    captcha_verify_timeout_seconds: float = 5.0

    @property
    def redis_url(self) -> str:
        return self.redis.get_url(self.prod)

    @property
    def postgres_url(self) -> str:
        return self.postgres.get_db_link()

    @property
    @computed_field
    def issuer(self) -> str:
        return (
            "https://cognito-idp."
            f"{self.aws.region}.amazonaws.com/{self.aws.user_pool_id}"
        )

    @property
    @computed_field
    def jwks_url(self) -> str:
        return f"{self.issuer}/.well-known/jwks.json"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_max_split=ENV_NESTED_MAX_SPLIT,
        env_nested_delimiter="_",
        extra="ignore",
    )


settings = AppSettings()  # type: ignore[call-arg]
