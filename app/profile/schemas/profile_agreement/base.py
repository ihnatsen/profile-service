"""
Base schemas for profile module.

Contains shared base models used across request/response schemas.
"""

from app.auth.schemas.base import CamelModel
from app.core.enums.profile_enums import ConsentType


class ConsentBase(CamelModel):
    """Base model for user consent."""

    consent_type: ConsentType

    class Config:
        use_enum_values = True
