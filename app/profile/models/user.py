"""
User model for profile service.
"""

from sqlalchemy import Column, String, Date, Enum
from sqlalchemy.orm import relationship

from app.core.enums.profile_enums import ProfileType
from app.core.db.base import BaseModel


class User(BaseModel):
    """User table with profile information."""

    __tablename__ = "users"

    profile_type: ProfileType = Column(  # type: ignore[assignment]
        Enum(ProfileType, name="profile_type_enum"),
        nullable=False,
        default=ProfileType.TEMPORARY,
    )

    # Personal info
    first_name = Column(String(30))
    last_name = Column(String(30))
    middle_name = Column(String(30))
    passport_id = Column(String(20), unique=True, index=True)
    birth_date = Column(Date)

    # contact info
    email = Column(String(55), nullable=False, unique=True)
    phone = Column(String(32), nullable=False)

    auth_credential = relationship("AuthCredential", back_populates="user")
    consents = relationship("Consent", back_populates="user")
