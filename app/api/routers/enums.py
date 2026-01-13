"""
Profile API Enums (deprecated).

This module re-exports enums from app.core.enums for backward compatibility.
New code should import directly from app.core.enums instead.
"""

from app.core.enums import ConsentType as ConsentTypeEnum

__all__ = [
    "ConsentTypeEnum",
]
