from pydantic import BaseModel, field_validator
from typing import List, Optional


class SuccessMessageResponse(BaseModel):
    message: str

class FieldError(BaseModel):
    key: str
    message: str


class FieldErrorsGroup(BaseModel):
    field_name: str
    errors: List[FieldError]


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: Optional[List[FieldErrorsGroup]] = None

    @field_validator("details", mode="before")
    @classmethod
    def convert_dict_to_nested(cls, value):
        if isinstance(value, dict):
            return [
                {
                    "field_name": field,
                    "errors": errors,
                }
                for field, errors in value.items()
            ]
        return value
