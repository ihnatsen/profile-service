"""
Response schemas for profile module.

Contains all Pydantic models for profile-related API responses.
"""

from datetime import datetime
from uuid import UUID

from pydantic import EmailStr

from app.auth.schemas.base import CamelModel


class CreateProfileResponse(CamelModel):
    """Response after successful profile creation."""

    user_id: UUID | str
    email: EmailStr
    message: str
    expires_at: datetime
