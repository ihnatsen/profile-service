"""
Response schemas for profile module.

Contains all Pydantic models for profile-related API responses.
"""

from uuid import UUID

from pydantic import Field

from app.auth.schemas.base import CamelModel


class CreateProfileResponse(CamelModel):
    """Response after successful profile creation."""

    user_id: UUID | str = Field(..., alias="userId")
    redirect_target: str | None = Field(default=None, alias="redirectTarget")
