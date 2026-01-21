"""
Database enums (deprecated).

This module re-exports enums from app.core.enums for backward compatibility.
New code should import directly from app.core.enums instead.
"""

from app.core.enums import ConsentType, ProfileType

__all__ = [
    "ProfileType",
    "ConsentType",
]
