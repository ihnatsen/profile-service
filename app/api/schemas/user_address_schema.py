from pydantic import field_validator, model_validator, Field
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
    type: str | None = None
    street: str
    house_number: str = Field(..., alias="houseNumber")
    apartment: str
    country: str = "Poland"
    postal_code: str = Field(..., alias="postalCode")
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
    registration_address: Address = Field(..., alias="registrationAddress")
    billing_address: Address | None = Field(None, alias="billingAddress")
    billing_same_as_registration: bool = Field(False, alias="billingSameAsRegistration")

    model_config = {
        "json_schema_extra": {
            "example": {
                "billingAddress": {
                    "apartment": "4B",
                    "city": "Warszawa",
                    "country": "Poland",
                    "houseNumber": "10A",
                    "postalCode": "00-001",
                    "street": "Centralna",
                    "type": "registration"
                },
                "billingSameAsRegistration": True,
                "registrationAddress": {
                    "apartment": "4B",
                    "city": "Warszawa",
                    "country": "Poland",
                    "houseNumber": "10A",
                    "postalCode": "00-001",
                    "street": "Centralna",
                    "type": "registration"
                }
            }
        }
    }

    @model_validator(mode="after")
    def copy_billing_if_needed(self):
        if self.billing_same_as_registration:
            self.billing_address = self.registration_address
        return self