"""
Profile schemas package.

Exports all profile-related schemas for clean imports.
"""

from .base import ConsentBase
from .request import ConsentRequest, CreateProfileRequest
from .response import CreateProfileResponse

__all__ = [
    "ConsentBase",
    "ConsentRequest",
    "CreateProfileRequest",
    "CreateProfileResponse",
]
