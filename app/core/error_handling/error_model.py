from typing import Dict, Optional, List
from pydantic import BaseModel

from app.core.enums.errors import ErrorCode


class ErrorDetail(BaseModel):
    """Individual error detail with key and message"""

    key: str
    message: str


class ErrorResponse(BaseModel):
    """Complete error response structure"""

    code: ErrorCode
    message: str
    details: Optional[Dict[str, List[ErrorDetail]]] = None
