"""
AuthCredential model for authentication data.
"""

from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.core.db.base import BaseModel


class AuthCredential(BaseModel):
    """Authentication credentials table."""

    __tablename__ = "auth_credentials"

    user_id = Column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), unique=True
    )
    temporary_password_hash = Column(String(512))
    temporary_expires_at = Column(DateTime(timezone=True))
    permanent_password_hash = Column(String(512))

    user = relationship("User", back_populates="auth_credential")
