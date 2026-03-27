class OTPError(Exception):
    """Base class for OTP-related exceptions."""


class OTPStorageError(OTPError):
    """Raised when Redis storage or retrieval fails."""


class OTPNotFoundError(OTPError):
    """Raised when OTP does not exist or has expired."""


class OTPInvalidError(OTPError):
    """Raised when the provided OTP is invalid."""


class OTPEmailSendError(OTPError):
    """Raised when sending OTP email fails."""
