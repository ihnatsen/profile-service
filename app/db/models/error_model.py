from typing import Dict, List
from pydantic import BaseModel

class ErrorDetail(BaseModel):
    key: str
    message: str

class ErrorResponse(BaseModel):
    status: int
    code: str
    message: str
    details: Dict[str, List[ErrorDetail]] | None = None
