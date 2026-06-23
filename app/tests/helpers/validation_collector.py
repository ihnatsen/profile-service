"""
Helper for collecting validation errors in tests.
"""

import pytest
from typing import Any, Callable, List, Dict, Optional
from app.core.exceptions.base_exceptions import FieldValidationError


def collect_field_errors(func: Callable, value: Any) -> List[FieldValidationError]:
    """
    Run validator and return the *list* of FieldValidationError objects
    produced by the collector.
    """
    with pytest.raises(FieldValidationError) as exc_info:
        func(value)

    root = exc_info.value

    assert isinstance(root.errors, list)
    assert all(isinstance(e, FieldValidationError) for e in root.errors)

    return root.errors


def collect_multiple_field_errors(func: Callable, value: Any) -> List[FieldValidationError]:
    """
    Collect multiple field validation errors from a validator.
    """
    try:
        func(value)
        return []
    except FieldValidationError as e:
        if hasattr(e, 'errors') and isinstance(e.errors, list):
            return e.errors
        return [e]


def get_field_error_messages(errors: List[FieldValidationError]) -> Dict[str, List[str]]:
    """
    Convert a list of FieldValidationError objects to a dictionary
    mapping field names to error messages.
    """
    result: Dict[str, List[str]] = {}
    for error in errors:
        field = getattr(error, 'field', 'unknown')
        message = getattr(error, 'message', str(error))

        if field not in result:
            result[field] = []
        result[field].append(message)

    return result


def assert_field_error(
    errors: List[FieldValidationError],
    expected_field: str,
    expected_message: Optional[str] = None
) -> None:
    """
    Assert that a specific field error exists in the list.
    """
    found = False
    for error in errors:
        field = getattr(error, 'field', None)
        if field == expected_field:
            found = True
            if expected_message is not None:
                message = getattr(error, 'message', str(error))
                assert expected_message in message, \
                    f"Expected message '{expected_message}' not found in '{message}'"
            break

    assert found, f"Field error for '{expected_field}' not found"
