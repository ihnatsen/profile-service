"""
Consent model for user agreements.
"""

from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    String,
    Enum,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.core.enums.profile_enums import ConsentType
from app.core.db.base import BaseModel


class Consent(BaseModel):
    """User consents table."""

    __tablename__ = "consents"
    __table_args__ = (UniqueConstraint("user_id", "consent_type"),)

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"))
    consent_type: ConsentType = Column(  # type: ignore[assignment]
        Enum(ConsentType, name="consent_type_enum")
    )
    consent_version = Column(String, nullable=True)
    accepted_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    user = relationship("User", back_populates="consents")
