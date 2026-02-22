from pydantic import BaseModel
from typing import List


class CityListResponse(BaseModel):
    count: int
    data: List[str]