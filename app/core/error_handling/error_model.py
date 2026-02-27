from typing import Dict, Optional, List

from app.auth.schemas.base import CamelModel
from app.core.enums.errors import ErrorCode


class ErrorDetail(CamelModel):
    """Individual error detail with key and message"""

    key: str
    message: str


class ErrorResponse(CamelModel):
    """Complete error response structure"""

    code: ErrorCode
    message: str
    details: Optional[Dict[str, List[ErrorDetail]]] = None
