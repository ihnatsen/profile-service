"""
AuthCredential model for authentication data.
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.db.models.base import BaseModel


class AuthCredential(BaseModel):
    """Authentication credentials table."""

    __tablename__ = "auth_credentials"

    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    temporary_password_hash = Column(String(512))
    temporary_expires_at = Column(DateTime(timezone=True))
    permanent_password_hash = Column(String(512))

    user = relationship("User", back_populates="auth_credential")
