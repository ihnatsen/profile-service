"""
Profile API Enums.

Contains all enum definitions for profile-related API endpoints.
"""

from enum import Enum


class ConsentTypeEnum(str, Enum):
    """Valid consent types for user agreements."""

    BANKING_AGREEMENT = "BANKING_AGREEMENT"
    PRIVACY_POLICY = "PRIVACY_POLICY"
    TERMS_AND_CONDITIONS = "TERMS_AND_CONDITIONS"
