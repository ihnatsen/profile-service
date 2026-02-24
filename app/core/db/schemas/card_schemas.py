from app.auth.schemas.base import CamelModel


class Card(CamelModel):
    id: int | None = None
    number: str | None = None
