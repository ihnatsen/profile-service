import re
from pydantic import BaseModel, field_validator,model_validator

def validate_city(value: str) -> str:
    value = value.strip()
    if not (3 <= len(value) <= 40):
        raise ValueError("City must be 3–40 characters long")


    pattern = r"^[A-Za-ząćęłńóśźżĄĆĘŁŃÓŚŹŻ \-]+$"
    if not re.match(pattern, value):
        raise ValueError("City contains invalid characters")


    if value[0] in (" ", "-") or value[-1] in (" ", "-"):
        raise ValueError("City cannot start or end with space or hyphen")

    return value


def validate_street(value: str) -> str:
    value = value.strip()
    if not (3 <= len(value) <= 60):
        raise ValueError("Street must be 3–60 characters long")


    for word in value.split():
        if len(word) > 20:
            raise ValueError("Each street name word must be ≤20 characters")


    pattern = r"^[A-Za-z0-9ąćęłńóśźżĄĆĘŁŃÓŚŹŻ \-]+$"
    if not re.match(pattern, value):
        raise ValueError("Street contains invalid characters")


    if not re.search(r"[A-Za-ząćęłńóśźżĄĆĘŁŃÓŚŹŻ]", value):
        raise ValueError("Street must contain at least one letter")


    if value[0] in (" ", "-") or value[-1] in (" ", "-"):
        raise ValueError("Street cannot start or end with space or hyphen")

    return value


def validate_house_number(value: str) -> str:
    value = value.strip()

    if not (1 <= len(value) <= 7):
        raise ValueError("House number must be 1–7 characters")

    # digits, letters, max one "/" or "-" allowed
    pattern = r"^[A-Za-z0-9]+([/-]?[A-Za-z0-9]+)?$"
    if not re.match(pattern, value):
        raise ValueError("Invalid house number format")

    # count "/" and "-" occurrences
    if value.count("/") > 1 or value.count("-") > 1:
        raise ValueError("House number can contain max one '/' or '-'")

    return value


def validate_apartment(value: str | None) -> str | None:
    if value is None or value == "":
        return value

    value = value.strip()

    if not (1 <= len(value) <= 7):
        raise ValueError("Apartment must be 1–7 characters")

    if not re.match(r"^[A-Za-z0-9]+$", value):
        raise ValueError("Invalid apartment format")

    return value


def validate_postal_code(value: str) -> str:
    pattern = r"^[0-9]{2}-[0-9]{3}$"
    if not re.match(pattern, value):
        raise ValueError("Postal code must be in format XX-XXX")
    return value


class Address(BaseModel):
    street: str
    house_number: str
    apartment: str | None = None
    country: str = "Poland"
    postal_code: str
    city: str


    _validate_street = field_validator("street")(validate_street)
    _validate_house = field_validator("house_number")(validate_house_number)
    _validate_apartment = field_validator("apartment")(validate_apartment)
    _validate_postal = field_validator("postal_code")(validate_postal_code)
    _validate_city = field_validator("city")(validate_city)


class AddressInfo(BaseModel):
    registration: Address
    billing: Address | None = None
    billing_same_as_registration: bool = False

    @model_validator(mode="after")
    def copy_billing_if_needed(self):
        if self.billing_same_as_registration:
            self.billing = self.registration
        return self

