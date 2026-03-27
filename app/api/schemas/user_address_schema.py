from pydantic import field_validator, model_validator

from app.auth.schemas.base import CamelModel
from app.core.validators.address_validators import (
    validate_city,
    validate_street,
    validate_house_number,
    validate_apartment,
    validate_postal_code,
)


class ValidationError(Exception):
    def __init__(self, errors: dict):
        self.errors = errors
        super().__init__("Validation failed")


class Address(CamelModel):
    street: str
    house_number: str
    apartment: str
    country: str = "Poland"
    postal_code: str
    city: str

    @field_validator("street")
    @classmethod
    def validate_street_field(cls, value: str) -> str:
        return validate_street(value)

    @field_validator("house_number")
    @classmethod
    def validate_house_field(cls, value: str) -> str:
        return validate_house_number(value)

    @field_validator("apartment")
    @classmethod
    def validate_apartment_field(cls, value: str) -> str:
        # Address API requires apartment and validate_apartment will raise
        # when missing or invalid.
        return validate_apartment(value)

    @field_validator("postal_code")
    @classmethod
    def validate_postal_field(cls, value: str) -> str:
        return validate_postal_code(value)

    @field_validator("city")
    @classmethod
    def validate_city_field(cls, value: str) -> str:
        return validate_city(value)


class AddressInfo(CamelModel):
    registration: Address
    billing: Address | None = None
    billing_same_as_registration: bool = False

    @model_validator(mode="after")
    def copy_billing_if_needed(self):
        if self.billing_same_as_registration:
            self.billing = self.registration
        return self
