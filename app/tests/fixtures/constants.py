# ============ Error Constants ============
class ErrorConstants:
    """Constants for error messages to avoid duplication"""

    VALIDATION_FAILS = "Validation fails"
    POSTAL_CODE_MISMATCH = "validation.postalCode.mismatch"
    INVALID_POSTAL_CODE = "Invalid postal code for this city"
    VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
    REGISTRATION_ADDRESS_POSTAL_CODE = "registrationAddress.postalCode"
    BILLING_ADDRESS_POSTAL_CODE = "billingAddress.postalCode"
    OTP_INVALID_CODE = "OTP_INVALID"
    USER_BLOCKED_CODE = "USER_BLOCKED"


# ============ Redis Key Constants ============
class RedisKeyConstants:
    """Constants for Redis key patterns"""

    REGISTRATION_ADDRESS_KEY = "registration:{}:address"
    OTP_KEY_PATTERN = "otp:{}"
    OTP_LOCK_KEY_PATTERN = "otp:lock:{}"
    OTP_WRONG_ATTEMPTS_KEY_PATTERN = "otp:wrong:{}"


# ============ Route Constants ============
class RouteConstants:
    """Constants for route paths"""

    ADDRESS_REGISTRATION_PATH = "/registration/address"
    AUTH_SIGN_IN_PATH = "/auth/sign-in"
    AUTH_SIGN_UP_PATH = "/auth/sign-up"
    AUTH_SIGN_OUT_PATH = "/auth/sign-out"
    HEALTH_CHECK_PATH = "/health"


# ============ HTTP Status Constants ============
class HttpStatusConstants:
    """HTTP status codes for tests"""

    OK = 200
    CREATED = 201
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    NOT_FOUND = 404
    CONFLICT = 409
    UNPROCESSABLE_ENTITY = 422
    TOO_MANY_REQUESTS = 429
    INTERNAL_SERVER_ERROR = 500


# ============ Test Data Constants ============
class TestDataConstants:
    """Common test data values"""

    TEST_EMAIL = "user@example.com"
    TEST_PHONE = "+48123456789"
    VALID_POSTAL_CODE = "00-001"
    VALID_CITY = "Warszawa"
    TEST_PASSWORD = "ValidPass1!"
    TEST_SESSION = "session-abc"
    VALID_OTP = "123456"
    INVALID_OTP = "999999"


# ============ Account & Financial Constants ============
ACCOUNT_BALANCE = 1000.00
ACCOUNT_CURRENCY = "EUR"
ACCOUNT_TYPE = "student_account"
CARD_BALANCE = 500.00
CARD_CURRENCY = "PLN"
DEPOSIT_CURRENCY = "EUR"
LOAN_CURRENCY = "PLN"


# ============ Helper Function ============
def create_expected_error_detail(field=None, error_key=None, error_message=None):
    """Create expected error detail structure for assertions"""
    if field and error_key and error_message:
        return {
            "code": ErrorConstants.VALIDATION_ERROR_CODE,
            "message": ErrorConstants.VALIDATION_FAILS,
            "details": {
                field: {
                    "key": error_key,
                    "message": error_message,
                }
            },
        }
    return {
        "code": ErrorConstants.VALIDATION_ERROR_CODE,
        "message": ErrorConstants.VALIDATION_FAILS,
        "details": {
            ErrorConstants.REGISTRATION_ADDRESS_POSTAL_CODE: {
                "key": ErrorConstants.POSTAL_CODE_MISMATCH,
                "message": ErrorConstants.INVALID_POSTAL_CODE,
            }
        },
    }
