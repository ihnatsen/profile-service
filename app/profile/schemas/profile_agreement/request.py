"""
Request schemas for profile module.

Contains all Pydantic models for profile-related API requests.
"""

from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.auth.schemas.base import CamelModel
from app.core.validators.address_validators import (
    validate_apartment,
    validate_city,
    validate_house_number,
    validate_postal_code,
    validate_street,
)
from app.profile.helpers.contact_info_validators import validate_email, validate_phone

# Import existing validators so they run at Pydantic parsing time
from app.profile.helpers.personal_info_validators import (
    validate_birth_date,
    validate_name,
    validate_passport,
)
from app.profile.schemas.profile_agreement.base import ConsentBase


class ConsentRequest(ConsentBase):
    """User consent for a specific agreement."""

    pass


class PersonalInfo(BaseModel):
    first_name: str = Field(..., alias="firstName")
    last_name: str = Field(..., alias="lastName")
    middle_name: str | None = Field(None, alias="middleName")
    passport_id: str = Field(..., alias="passportId")
    birth_date: date = Field(..., alias="birthDate")

    @field_validator("first_name")
    @classmethod
    def _v_first_name(cls, v: str) -> str:
        validate_name(v, "First name")
        return v

    @field_validator("last_name")
    @classmethod
    def _v_last_name(cls, v: str) -> str:
        validate_name(v, "Last name")
        return v

    @field_validator("middle_name")
    @classmethod
    def _v_middle_name(cls, v: str | None) -> str | None:
        # Treat empty string as missing/optional
        if v is None or v == "":
            return None
        validate_name(v, "Middle name")
        return v

    @field_validator("passport_id")
    @classmethod
    def _v_passport(cls, v: str) -> str:
        # normalize spaces then validate
        cleaned = v.replace(" ", "")
        validate_passport(cleaned)
        return cleaned

    @field_validator("birth_date", mode="before")
    @classmethod
    def _v_birth_date_before(cls, v) -> date:
        """Require the incoming birthDate to be a string in DD/MM/YYYY.

        We run this as a before-validator to inspect the raw input. If it's
        not a string in the expected format we reject the request. On
        success we parse it into a datetime.date which is stored on the
        model.
        """
        if not isinstance(v, str):
            # Reject ISO/date objects to enforce the DD\MM\YYYY text format
            raise ValueError("birthDate must be provided as DD\\MM\\YYYY string")

        # validate_birth_date will check format, ranges and calendar validity
        validate_birth_date(v)

        # Convert to date for the model (expect backslash separator)
        try:
            dt = datetime.strptime(v, "%d\\%m\\%Y")
        except Exception:
            raise ValueError("Invalid birthDate format; expected DD\\MM\\YYYY")

        return dt.date()


class Address(BaseModel):
    type: str | None = None
    street: str
    house_number: str = Field(..., alias="houseNumber")
    apartment: str = Field(..., alias="apartment")
    country: str = Field("Poland")
    postal_code: str = Field(..., alias="postalCode")
    city: str

    @field_validator("street")
    @classmethod
    def _v_street(cls, v: str) -> str:
        validate_street(v)
        return v

    @field_validator("house_number")
    @classmethod
    def _v_house_number(cls, v: str) -> str:
        validate_house_number(v)
        return v

    @field_validator("apartment")
    @classmethod
    def _v_apartment(cls, v: str) -> str:
        # Apartment is required and must be validated
        validate_apartment(v)
        return v

    @field_validator("postal_code")
    @classmethod
    def _v_postal_code(cls, v: str) -> str:
        validate_postal_code(v)
        return v

    @field_validator("city")
    @classmethod
    def _v_city(cls, v: str) -> str:
        validate_city(v)
        return v


class RawAddress(BaseModel):
    """Legacy passthrough address shape.
    Keeps both camelCase and snake_case keys.
    """

    type: str | None = None
    street: str | None = None
    houseNumber: str | None = None
    house_number: str | None = None
    apartment: str | None = None

    @field_validator("street")
    @classmethod
    def _v_street(cls, v: str) -> str:
        validate_street(v)
        return v

    @field_validator("house_number")
    @classmethod
    def _v_house_number(cls, v: str) -> str:
        validate_house_number(v)
        return v

    @field_validator("apartment")
    @classmethod
    def _v_apartment(cls, v: str | None) -> str | None:
        # RawAddress keeps apartment optional for legacy payloads, but when
        # provided it must meet the new stricter rules.
        if v is None or v == "":
            return None
        validate_apartment(v)
        return v

    @field_validator("postal_code")
    @classmethod
    def _v_postal_code(cls, v: str) -> str:
        validate_postal_code(v)
        return v

    @field_validator("city")
    @classmethod
    def _v_city(cls, v: str) -> str:
        validate_city(v)
        return v

    country: str | None = None
    postalCode: str | None = None
    postal_code: str | None = None
    city: str | None = None


class RawAgreement(BaseModel):
    type: str | None = None
    version: str | None = None

    @field_validator("type")
    @classmethod
    def _v_agreement_type(cls, v: str | None) -> str | None:
        # Allow missing type; empty/blank is considered invalid
        if v is None:
            return None
        s = v.strip()
        if not s:
            raise ValueError("agreement.type is empty")
        return s


class RawContact(BaseModel):
    email: str | None = None
    phone: str | None = None

    @field_validator("email")
    @classmethod
    def _v_email(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        validate_email(v)
        return v

    @field_validator("phone")
    @classmethod
    def _v_phone(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        validate_phone(v)
        return v


class CreateProfileRequest(CamelModel):
    """Request to create temporary user profile."""

    addresses: list[Address]
    # Optional flag: when true client explicitly requests that billing
    # address be treated as same as registration. Default False.
    billing_same_as_registration: bool = Field(False, alias="billingSameAsRegistration")
    agreements: list[RawAgreement]
    contact: RawContact
    personal_info: PersonalInfo = Field(..., alias="personalInfo")
    redirect_target: str | None = Field(default=None, alias="redirectTarget")

    model_config = {"populate_by_name": True}

    @field_validator("agreements")
    @classmethod
    def validate_all_consents_present(cls, v: list[RawAgreement]) -> list[RawAgreement]:
        # We don't require exact consent objects here, validation of
        # consent types happens in the service layer when mapping to
        # internal ConsentType enum. Keep this hook for backwards
        # compatibility if needed.
        return v
