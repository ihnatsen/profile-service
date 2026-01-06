from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# Database
class Settings(BaseSettings):
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str
    DB_HOST: str
    DB_PORT: int

    # Redis settings
    REDIS_HOST: str
    REDIS_PORT: int
    REDIS_DB: int
    REDIS_PASSWORD: str | None = None

    SECRET_KEY: str
    SESSION_EXPIRE_SECONDS: int

    # locals
    ACCOUNTS_URL: str
    CARDS_URL: str
    PROCESSING_CENTER_URL: str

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

    model_config = SettingsConfigDict(env_file=".env")

    @property
    def get_db_link(self):
        return (
            f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )


settings = Settings()  # type: ignore[call-arg]
