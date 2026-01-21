"""
Profile schemas package.

Exports all profile-related schemas for clean imports.
"""

from app.modules.profile.schemas.base import ConsentBase
from app.modules.profile.schemas.request import (
    ConsentRequest,
    CreateProfileRequest,
)
from app.modules.profile.schemas.response import CreateProfileResponse

__all__ = [
    "ConsentBase",
    "ConsentRequest",
    "CreateProfileRequest",
    "CreateProfileResponse",
]
