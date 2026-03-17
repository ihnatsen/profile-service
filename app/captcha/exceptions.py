class CaptchaServiceError(Exception):
    """Base exception for all CAPTCHA-related errors."""


class CaptchaTimeoutError(CaptchaServiceError):
    """Raised when CAPTCHA service times out."""


class CaptchaNetworkError(CaptchaServiceError):
    """Raised for network issues communicating with CAPTCHA service."""