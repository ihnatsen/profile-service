# tests/tests/helpers/validation_collector.py
"""Helper for collecting validation errors in tests"""
from typing import Any, Callable, List

import pytest

from app.core.exceptions.base_exceptions import FieldValidationError


def collect_field_errors(func: Callable, value: Any) -> List[FieldValidationError]:
    """Run validator and return list of FieldValidationError objects"""
    with pytest.raises(FieldValidationError) as exc_info:
        func(value)

    root = exc_info.value
    assert isinstance(root.errors, list)
    assert all(isinstance(e, FieldValidationError) for e in root.errors)
    return root.errors
