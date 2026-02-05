from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Settings for password validation"""

    PASSWORD_MIN_LENGTH: int = 8
    PASSWORD_MAX_LENGTH: int = 20
    PASSWORD_REQUIRE_UPPERCASE: bool = True
    PASSWORD_REQUIRE_NUMBER: bool = True
    PASSWORD_REQUIRE_LOWERCASE: bool = True
    PASSWORD_REQUIRE_SYMBOL: bool = True


password_settings = Settings()
