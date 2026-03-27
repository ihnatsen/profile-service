class CaptchaServiceError(Exception):
    """Base exception for all CAPTCHA-related errors."""


class CaptchaTimeoutError(CaptchaServiceError):
    """Raised when CAPTCHA service times out."""


class CaptchaNetworkError(CaptchaServiceError):
    """Raised for network issues communicating with CAPTCHA service."""


class CaptchaInvalidError(CaptchaServiceError):
    """Raised when the CAPTCHA provider reports a token as invalid/expired."""

    def __init__(self, error_codes: list[str] | None = None):
        super().__init__("CAPTCHA validation failed")
        self.error_codes = error_codes or []

