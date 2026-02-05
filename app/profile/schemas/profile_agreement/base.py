"""
Base schemas for profile module.

Contains shared base models used across request/response schemas.
"""

from pydantic import BaseModel

from app.core.enums.profile_enums import ConsentType


class ConsentBase(BaseModel):
    """Base model for user consent."""

    consent_type: ConsentType

    class Config:
        use_enum_values = True
