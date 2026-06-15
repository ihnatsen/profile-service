import re

# Length validations
EMAIL_MIN_LENGTH = 6
EMAIL_MAX_LENGTH = 55
# Phone: E.164 requires at least 11 digits and allows up to 15 digits
PHONE_MIN_LENGTH = 11
PHONE_MAX_LENGTH = 15

# Allowed country/region codes (ISO 3166-1 alpha-2)
ALLOWED_REGIONS = frozenset(
    [
        "BE",
        "FR",
        "DE",
        "IT",
        "PL",
        "ES",
        "SE",
        "GB",
        "CZ",
        "BG",
    ]
)

# Regex patterns
# Email: local part must start with alnum, special chars (._-) only between
# alnum groups. Domain labels allow letters/numbers/dashes, final TLD >=2
EMAIL_REGEX = re.compile(
    r"^[A-Za-z0-9]+(?:[._+\-][A-Za-z0-9]+)*@"
    r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*(?:\.[A-Za-z]{2,})+$"
)

# Phone: strict E.164-like pattern — must start with '+' and contain digits
# only. Length checks (min/max) are enforced separately using constants.
PHONE_REGEX = re.compile(r"^\+\d+$")
