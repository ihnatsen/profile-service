"""
Profile-related enums.

Contains all enum types used in profile domain.
"""

from enum import StrEnum


class ProfileType(StrEnum):
    """Type of user profile: temporary or permanent."""

    TEMPORARY = "TEMPORARY"
    PERMANENT = "PERMANENT"


class ConsentType(StrEnum):
    """Types of user consents."""

    BANKING_AGREEMENT = "BANKING_AGREEMENT"
    PRIVACY_POLICY = "PRIVACY_POLICY"
    TERMS_AND_CONDITIONS = "TERMS_AND_CONDITIONS"


class AddressType(StrEnum):
    """Address roles used for storing addresses."""

    REGISTRATION = "registration"
    BILLING = "billing"
