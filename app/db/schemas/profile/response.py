"""
Response schemas for profile module.

Contains all Pydantic models for profile-related API responses.
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr


class CreateProfileResponse(BaseModel):
    """Response after successful profile creation."""

    user_id: int
    email: EmailStr
    temporary_password: str
    expires_at: datetime
