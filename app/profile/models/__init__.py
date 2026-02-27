"""
Database models package.

Exports all models for easy imports.
"""

from app.core.enums.profile_enums import ConsentType, ProfileType
from app.profile.models.auth_credential import AuthCredential
from app.core.db.base import BaseModel
from app.profile.models.consent import Consent
from app.profile.models.address import Address
from app.profile.models.user import User

__all__ = [
    "BaseModel",
    "User",
    "AuthCredential",
    "Consent",
    "Address",
    "ProfileType",
    "ConsentType",
]
