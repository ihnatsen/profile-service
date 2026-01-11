import re

from datetime import date
# Regex patterns
POLISH_CHARS = "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ"
ALLOWED_SEPARATORS = [" ", "-", "'"]


NAME_REGEX = re.compile(r"^[A-Za-z" + POLISH_CHARS + r"][A-Za-z" + POLISH_CHARS + r" \-']*$", re.UNICODE)
PASSPORT_REGEX = re.compile(
    r"^(?:[0-9]{7,20}|(?=[A-Z0-9]{7,20}$)(?=.*[0-9]{3,})(?=.*[A-Z])[A-Z0-9]{7,20})$"
)
BIRTHDATE_REGEX = re.compile(r"^(0[1-9]|[12][0-9]|3[01])/(0[1-9]|1[0-2])/([0-9]{4})$")

def __format_name(value: str) -> str:
    if not value:
        return value

    # Trim and collapse spaces
    value = " ".join(value.strip().split())

    # Remove spaces around separators
    for sep in ["-", "'"]:
        value = re.sub(rf"\s*{sep}\s*", sep, value)

    # Split by space, hyphen, apostrophe
    parts = re.split(r"([\-'\s])", value)

    formatted_parts = []
    for part in parts:
        if part in ALLOWED_SEPARATORS:
            formatted_parts.append(part)
        elif part:
            formatted_parts.append(part[0].upper() + part[1:].lower())
    return "".join(formatted_parts)


# --- Validators ---
def validate_name(value: str, field_name: str = "Name") -> str:
    formatted = __format_name(value)

    if not (2 <= len(formatted) <= 30):
        raise ValueError("Must be between 2 and 30 characters long")

    if not NAME_REGEX.search(formatted):
        raise ValueError(f"{field_name} must contain letters from the Latin alphabet or Polish national characters.")

    if formatted[0] in ALLOWED_SEPARATORS or formatted[-1] in ALLOWED_SEPARATORS:
        raise ValueError("Special characters cannot be the first or last character.")

    return formatted


def validate_passport(value: str) -> str:
    value = value.strip().upper()

    if not PASSPORT_REGEX.match(value):
        raise ValueError(
            "Must be between 7 and 20 characters long. Passport ID must contain at least 3 digits and can contain capital Latin letters"
        )
    return value


def validate_birth_date(value: str) -> date:
    if re.search(r"[^0-9/]", value):
        raise ValueError("Date of birth must contain only digits.")

    if not BIRTHDATE_REGEX.match(value):
        raise ValueError("Invalid date.")

    try:
        day_str, month_str, year_str = value.split("/")
        day, month, year = int(day_str), int(month_str), int(year_str)
        parsed = date(year, month, day)

    except ValueError:
        raise ValueError("Invalid date.")

    today = date.today()
    if not (today.year - 100 <= year <= today.year):
        raise ValueError("Invalid date.")

    return parsed