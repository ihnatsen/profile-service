from pydantic import BaseModel
from typing import List, Dict
from app.core.enums.contact_enum import ErrorCode
from app.contact.schemas.base import ErrorDetail


class ContactValidationResponse(BaseModel):
    valid: bool

class ValidationErrorResponse(BaseModel):
    code: ErrorCode
    message: str
    details: Dict[str, List[ErrorDetail]] | None = None
