from pydantic import BaseModel
from typing import List, Dict
from app.core.enums.contact_enum import ErrorCode
from app.registration.schemas.contact_info.base import ErrorDetail


class ContactValidationResponse(BaseModel):
    valid: bool
