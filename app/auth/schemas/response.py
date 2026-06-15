from typing import List, Optional

from pydantic import field_validator

from app.auth.schemas.base import CamelModel


class SuccessMessageResponse(CamelModel):
    message: str


class FieldError(CamelModel):
    key: str
    message: str


class FieldErrorsGroup(CamelModel):
    field_name: str
    errors: List[FieldError]


class ErrorResponse(CamelModel):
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
