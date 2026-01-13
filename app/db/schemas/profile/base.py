"""
Base schemas for profile module.

Contains base models and enums used across profile schemas.
"""

from pydantic import BaseModel

from app.api.routers.enums import ConsentTypeEnum


class ConsentBase(BaseModel):
    """Base model for user consent."""

    consent_type: ConsentTypeEnum

    class Config:
        use_enum_values = True
