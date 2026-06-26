# models.py (in project root - C:\Users\KiuAdmin\Desktop\prettypretty\profile-service\models.py)

"""
Import all models here so Alembic can discover them.
"""

# Account models
from app.accounts.models import Account  # noqa: F401

# Contact Us models
from app.contact_us.models import CustomerInquiry  # noqa: F401
from app.contact_us.models import MarketingSubscription  # noqa: F401

# Import Base metadata for Alembic
from app.core.db.database import Base

# Profile models
from app.profile.models.address import Address  # noqa: F401
from app.profile.models.auth_credential import AuthCredential  # noqa: F401
from app.profile.models.consent import Consent  # noqa: F401
from app.profile.models.user import User  # noqa: F401

# These exports ensure Alembic can see all models
__all__ = [
    "Account",
    "CustomerInquiry",
    "MarketingSubscription",
    "Address",
    "AuthCredential",
    "Consent",
    "User",
    "Base",
]
