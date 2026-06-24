from typing import Dict, List, Optional

from app.auth.schemas.response import FieldError, FieldErrorsGroup


def convert_details(
    details: Optional[Dict[str, List[FieldError]]]
) -> Optional[List[FieldErrorsGroup]]:
    if not details:
        return None
    return [
        FieldErrorsGroup(field_name=field, errors=errors)
        for field, errors in details.items()
    ]
