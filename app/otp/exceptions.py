class OTPError(Exception):
    """Base class for OTP-related exceptions."""


class OTPStorageError(OTPError):
    """Raised when Redis storage or retrieval fails."""


class OTPNotFoundError(OTPError):
    """Raised when OTP does not exist."""


class OTPExpiredError(OTPError):
    """Raised when OTP has expired."""


class OTPInvalidError(OTPError):
    """Raised when the provided OTP is invalid."""

    def __init__(
        self,
        message: str = "Invalid OTP code",
        attempts_remaining: int | None = None,
    ):
        super().__init__(message)
        self.attempts_remaining = attempts_remaining


class OTPEmailSendError(OTPError):
    """Raised when sending OTP email fails."""


class OTPLockedError(OTPError):
    """Raised when OTP input is temporarily locked for the user."""

    def __init__(self, seconds: int):
        super().__init__(f"OTP locked for {seconds} seconds")
        self.seconds = seconds
