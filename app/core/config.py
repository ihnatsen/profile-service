from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from pydantic import HttpUrl, BaseModel
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# Redis settings from env
class RedisSettings(BaseModel):
    host: str
    port: int
    db: int
    password: Optional[str] = None

    def get_url(self, prod: bool) -> str:
        pwd = f":{self.password}@" if self.password else ""
        scheme = "rediss" if prod else "redis"
        return f"{scheme}://{pwd}{self.host}:{self.port}/{self.db}"


# Postgres settings from env
class PostgresSettings(BaseModel):
    host: str
    port: int
    user: str
    password: str
    db: str

    def get_db_link(self) -> str:
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.db}"


# AWS settings from env
class AwsSettings(BaseModel):
    region: str
    user_pool_id: str
    user_pool_client_id: str
    user_pool_client_secret: str


class AppSettings(BaseSettings):
    redis: RedisSettings
    postgres: PostgresSettings
    aws: AwsSettings
    secret_key: str
    session_expire_seconds: int
    default_email_from: str
    captcha_secret: str = "default_secret"
    prod: bool = False

    accounts_url: Optional[HttpUrl]
    cards_url: Optional[HttpUrl]
    processing_center_url: Optional[HttpUrl]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_max_split=1,
        env_nested_delimiter="_",
    )


settings = AppSettings() # type: ignore[call-arg]
