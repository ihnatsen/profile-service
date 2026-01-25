from pydantic import BaseModel


class Card(BaseModel):
    id: int | None = None
    number: str | None = None


