"""
Request schemas for profile module.

Contains all Pydantic models for profile-related API requests.
"""


from datetime import date

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


from app.auth.schemas.base import CamelModel
from app.core.enums.profile_enums import ConsentType
from app.profile.schemas.profile_agreement.base import ConsentBase


class ConsentRequest(ConsentBase):
    """User consent for a specific agreement."""

    pass


class PersonalInfo(BaseModel):
    first_name: str = Field(..., alias="firstName")
    last_name: str = Field(..., alias="lastName")
    middle_name: str | None = Field(None, alias="middleName")
    passport_id: str = Field(..., alias="passportID")
    birth_date: date = Field(..., alias="birthDate")


class Address(BaseModel):
    street: str
    house_number: str = Field(..., alias="houseNumber")
    apartment: str | None = Field(None, alias="apartment")
    country: str = Field("Poland")
    postal_code: str = Field(..., alias="postalCode")
    city: str


class RawAddress(BaseModel):
    """Frontend address shape (keeps both camelCase and snake_case keys)."""
    type: str | None = None
    street: str | None = None
    houseNumber: str | None = None
    house_number: str | None = None
    apartment: str | None = None
    country: str | None = None
    postalCode: str | None = None
    postal_code: str | None = None
    city: str | None = None


class RawAgreement(BaseModel):
    type: str | None = None


class RawContact(BaseModel):
    email: str | None = None
    phone: str | None = None


class CreateProfileRequest(CamelModel):
    """Request to create temporary user profile."""

    personal_info: PersonalInfo = Field(..., alias="personalInfo")
    registration_address: Address = Field(..., alias="registrationAddress")
    billing_address: Address | None = Field(None, alias="billingAddress")
    email: EmailStr
    phone: str
    consents: list[ConsentRequest]

    # Raw frontend shapes (camelCase) — optional, will be normalized
    raw_addresses: list[RawAddress] | None = Field(None, alias="addresses")
    raw_agreements: list[RawAgreement] | None = Field(None, alias="agreements")
    raw_contact: RawContact | None = Field(None, alias="contact")

    model_config = {"populate_by_name": True}

    @field_validator("consents")
    @classmethod
    def validate_all_consents_present(
        cls, v: list[ConsentRequest]
    ) -> list[ConsentRequest]:
        """Validate that all required consent types are provided."""
        required = {
            ConsentType.BANKING_AGREEMENT,
            ConsentType.PRIVACY_POLICY,
            ConsentType.TERMS_AND_CONDITIONS,
        }
        provided = {c.consent_type for c in v}
        missing = required - provided

        if missing:
            missing_names = ", ".join(c.value for c in missing)
            raise ValueError(f"Missing required consents: {missing_names}")

        return v

    @model_validator(mode="before")
    def normalize_frontend_shape(cls, values: dict) -> dict:
        """Transform frontend payload shape (addresses/agreements/contact)
        into the internal fields required by the model. Runs before
        Pydantic validation so required fields exist.
        """
        if not isinstance(values, dict):
            return values

        # Contact -> email/phone
        contact = values.get("contact")
        if contact and isinstance(contact, dict):
            if "email" not in values and contact.get("email"):
                values["email"] = contact.get("email")
            if "phone" not in values and contact.get("phone"):
                values["phone"] = contact.get("phone")

        # Addresses array: pick registration and billing
        raw_addresses = values.get("addresses")
        if isinstance(raw_addresses, list):
            reg = None
            bill = None
            for a in raw_addresses:
                if not isinstance(a, dict):
                    continue
                if a.get("type") == "registration":
                    reg = a
                elif a.get("type") == "billing":
                    bill = a

            if reg is not None and "registrationAddress" not in values:
                # Use camelCase alias keys so nested Address model accepts them
                values["registrationAddress"] = {
                    "street": reg.get("street"),
                    "houseNumber": reg.get("houseNumber")
                    or reg.get("house_number"),
                    "apartment": reg.get("apartment"),
                    "country": reg.get("country", "Poland"),
                    "postalCode": reg.get("postalCode")
                    or reg.get("postal_code"),
                    "city": reg.get("city"),
                }

            if bill is not None and "billingAddress" not in values:
                values["billingAddress"] = {
                    "street": bill.get("street"),
                    "houseNumber": bill.get("houseNumber")
                    or bill.get("house_number"),
                    "apartment": bill.get("apartment"),
                    "country": bill.get("country", "Poland"),
                    "postalCode": bill.get("postalCode")
                    or bill.get("postal_code"),
                    "city": bill.get("city"),
                }

            # Remove the raw addresses key so it doesn't remain duplicated
            values.pop("addresses", None)

    # Agreements -> consents (map to ConsentType)
        raw_agreements = values.get("agreements")
        if isinstance(raw_agreements, list) and "consents" not in values:
            cons = []
            for agr in raw_agreements:
                if not isinstance(agr, dict):
                    continue
                t = agr.get("type")
                if not isinstance(t, str):
                    continue
                # Try by enum name or by value
                ct = None
                try:
                    ct = ConsentType[t]
                except Exception:
                    try:
                        ct = ConsentType(t)
                    except Exception:
                        raise ValueError(f"Unknown consent type: {t}")

                cons.append({"consent_type": ct})

            values["consents"] = cons
            # Remove the raw agreements key to avoid duplication
            values.pop("agreements", None)
    # If contact was present, we've copied its pieces into email/phone;
    # remove it so the raw shape doesn't duplicate the normalized fields.
    values.pop("contact", None)

    return values
