from pydantic import BaseModel
from typing import Dict, List


class FieldError(BaseModel):
    key: str
    message: str

class ErrorResponse(BaseModel):
    code: str
    message: str
    details: Dict[str, List[FieldError]] | None = None