from pydantic_settings import BaseSettings
from pathlib import Path
from pydantic import HttpUrl
from dotenv import load_dotenv

load_dotenv()


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# Database
class Settings(BaseSettings):
    # Redis settings
    REDIS_HOST: str
    REDIS_PORT: str
    REDIS_DB: str
    REDIS_PASSWORD: str | None = None

    SECRET_KEY: str
    SESSION_EXPIRE_SECONDS: int

    # locals
    ACCOUNTS_URL: HttpUrl
    CARDS_URL: HttpUrl
    PROCESSING_CENTER_URL: HttpUrl

    # AWS
    AWS_REGION: str
    AWS_USER_POOL_ID: str
    AWS_USER_POOL_CLIENT_ID: str
    AWS_USER_POOL_CLIENT_SECRET: str

    # Email Form
    DEFAULT_EMAIL_FROM: str

    # CAPTCHA
    CAPTCHA_SECRET: str = "default_secret"

    # PROD
    PROD: bool

    # PostgreSQL settings
    POSTGRES_HOST: str
    POSTGRES_PORT: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
  
    # PROD
    PROD: bool

    model_config = {"env_file": ".env", "extra": "ignore"}

    @property
    def get_db_link(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def redis_url(self) -> str:
        """Redis connection URL."""
        password_part = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        scheme = "rediss" if self.PROD else "redis"
        return f"{scheme}://{password_part}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"


settings = Settings()  # type: ignore[call-arg]
