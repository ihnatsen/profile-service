import pytest

from app.core.exceptions.base_exceptions import FieldValidationError


def collect_field_errors(func, value):
    """
    Run validator and return the *list* of FieldValidationError objects
    produced by the collector.
    """
    with pytest.raises(FieldValidationError) as exc_info:
        func(value)

    root = exc_info.value

    # In your design, root.errors is:
    # - [root] for single-error cases
    # - [err1, err2, ...] for aggregated cases
    assert isinstance(root.errors, list)
    assert all(isinstance(e, FieldValidationError) for e in root.errors)

    return root.errors
