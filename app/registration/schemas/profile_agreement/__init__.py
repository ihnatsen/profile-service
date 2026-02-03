"""
Profile schemas package.

Exports all profile-related schemas for clean imports.
"""

from app.registration.schemas.profile_agreement.base import ConsentBase
from app.registration.schemas.profile_agreement.request import (
    ConsentRequest,
    CreateProfileRequest,
)
from app.registration.schemas.profile_agreement.response import CreateProfileResponse

__all__ = [
    "ConsentBase",
    "ConsentRequest",
    "CreateProfileRequest",
    "CreateProfileResponse",
]
