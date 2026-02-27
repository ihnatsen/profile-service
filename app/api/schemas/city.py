from typing import List

from app.auth.schemas.base import CamelModel


class CityListResponse(CamelModel):
    count: int
    data: List[str]