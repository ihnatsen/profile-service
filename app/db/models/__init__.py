"""
Database models package.

Exports all models for easy imports.
"""

from app.core.enums import ConsentType, ProfileType
from app.db.models.auth_credential import AuthCredential
from app.db.models.base import BaseModel
from app.db.models.consent import Consent
from app.db.models.user import User

__all__ = [
    "BaseModel",
    "User",
    "AuthCredential",
    "Consent",
    "ProfileType",
    "ConsentType",
]
