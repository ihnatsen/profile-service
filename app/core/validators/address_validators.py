import re

# Constants for validation
CITY_MIN_LENGTH = 3
CITY_MAX_LENGTH = 40
STREET_MIN_LENGTH = 3
STREET_MAX_LENGTH = 60
STREET_WORD_MAX_LENGTH = 20
HOUSE_NUMBER_MIN_LENGTH = 1
HOUSE_NUMBER_MAX_LENGTH = 7
APARTMENT_MIN_LENGTH = 1
APARTMENT_MAX_LENGTH = 7


def validate_city(value: str) -> str:
    value = value.strip()
    if not (CITY_MIN_LENGTH <= len(value) <= CITY_MAX_LENGTH):
        raise ValueError("validation.city")

    pattern = r"^[A-Za-ząćęłńóśźżĄĆĘŁŃÓŚŹŻ \-]+$"
    if not re.match(pattern, value):
        raise ValueError("validation.city")

    if value[0] in (" ", "-") or value[-1] in (" ", "-"):
        raise ValueError("validation.city")

    return value


def validate_street(value: str) -> str:
    # Do not silently accept leading/trailing spaces: reject if present
    if value != value.strip():
        # Make the error message consistent with name validator
        raise ValueError("Leading or trailing spaces are not allowed.")
    value = value.strip()
    if not (STREET_MIN_LENGTH <= len(value) <= STREET_MAX_LENGTH):
        raise ValueError("validation.street")

    for word in value.split():
        if len(word) > STREET_WORD_MAX_LENGTH:
            raise ValueError("validation.street")

    pattern = r"^[A-Za-z0-9ąćęłńóśźżĄĆĘŁŃÓŚŹŻ \-]+$"
    if not re.match(pattern, value):
        raise ValueError("validation.street")

    if not re.search(r"[A-Za-ząćęłńóśźżĄĆĘŁŃÓŚŹŻ]", value):
        raise ValueError("validation.street")

    if value[0] in (" ", "-") or value[-1] in (" ", "-"):
        raise ValueError("validation.street")

    return value


def validate_house_number(value: str) -> str:
    value = value.strip()

    if not (HOUSE_NUMBER_MIN_LENGTH <= len(value) <= HOUSE_NUMBER_MAX_LENGTH):
        raise ValueError("validation.houseNumber")

    pattern = r"^[A-Za-z0-9]+([/-]?[A-Za-z0-9]+)?$"
    if not re.match(pattern, value):
        raise ValueError("validation.houseNumber")

    if value.count("/") > 1 or value.count("-") > 1:
        raise ValueError("validation.houseNumber")

    return value


def validate_apartment(value: str) -> str:
    # Apartment must be provided and non-empty
    if value is None or value == "":
        raise ValueError("validation.apartment")

    value = value.strip()

    if not (APARTMENT_MIN_LENGTH <= len(value) <= APARTMENT_MAX_LENGTH):
        raise ValueError("validation.apartment")

    # Only letters and digits allowed (no spaces or special chars)
    if not re.match(r"^[A-Za-z0-9]+$", value):
        raise ValueError("validation.apartment")

    return value


def validate_postal_code(value: str) -> str:
    pattern = r"^[0-9]{2}-[0-9]{3}$"
    if not re.match(pattern, value):
        raise ValueError("validation.postalCode.format")
    return value
