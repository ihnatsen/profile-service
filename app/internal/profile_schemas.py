from app.auth.schemas.base import CamelModel
from uuid import UUID


class UserIdResponse(CamelModel):
    user_id: UUID


class UserDetails(CamelModel):
    id: UUID
    full_name: str
    street: str
    country: str
    city: str
    house_number: str
    apartment: str | None = None
    postal_code: str


class ListUserDetailsResponse(CamelModel):
    users: list[UserDetails]
