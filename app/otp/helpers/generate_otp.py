import secrets

# Default OTP configuration
DEFAULT_OTP_LENGTH: int = 6
DIGIT_BASE: int = 10


def generate_otp(length: int = DEFAULT_OTP_LENGTH) -> str:
    """Generate a numeric OTP of given length using a secure RNG.

    Parameters
    - length: number of digits in the OTP (default from module constant)
    """
    return "".join(str(secrets.randbelow(DIGIT_BASE)) for _ in range(length))
