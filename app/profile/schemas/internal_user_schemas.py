from datetime import date
from uuid import UUID

from pydantic import ConfigDict

from app.auth.schemas.base import CamelModel


class InternalUserResponse(CamelModel):
    """Minimal user information returned for internal service-to-service requests."""

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )

    id: UUID
    birth_date: date
