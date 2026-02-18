import re


# Length validations
EMAIL_MIN_LENGTH = 6
EMAIL_MAX_LENGTH = 55
PHONE_MIN_LENGTH = 11
ALLOWED_REGIONS = frozenset(["BE", "FR", "DE", "IT", "PL", "ES", "SE", "GB", "CZ", "BG"])

# Regex patterns
EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._-]+@[A-Za-z0-9._-]+\.[A-Za-z]{2,}$")

PHONE_REGEX = re.compile(r"^[\d\+\s\-\(\)]+$")
