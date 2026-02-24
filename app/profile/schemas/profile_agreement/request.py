"""
Request schemas for profile module.

Contains all Pydantic models for profile-related API requests.
"""

from pydantic import EmailStr, field_validator

from app.auth.schemas.base import CamelModel
from app.core.enums.profile_enums import ConsentType
from app.profile.schemas.profile_agreement.base import ConsentBase


class ConsentRequest(ConsentBase):
    """User consent for a specific agreement."""

    pass


class CreateProfileRequest(CamelModel):
    """Request to create temporary user profile."""

    email: EmailStr
    phone: str
    consents: list[ConsentRequest]

    @field_validator("consents")
    @classmethod
    def validate_all_consents_present(
        cls, v: list[ConsentRequest]
    ) -> list[ConsentRequest]:
        """Validate that all 3 required consent types are provided."""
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
