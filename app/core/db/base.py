"""
Base models for database tables.

BaseModel provides common fields (id, created_at, updated_at) for all tables.
This follows DRY principle and ensures consistency across all models.

Why BaseModel is needed:
- Avoid repeating id/timestamps in every model
- Automatic audit trail with created_at/updated_at
- Easy to extend with common fields (e.g., deleted_at for soft delete)
- Enforces consistency across all tables
"""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import Column, DateTime
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all database models."""

    pass


class BaseModel(Base):
    """Abstract base model with common fields for all tables.

    All models inherit from this to automatically get:
    - id: Primary key (UUID)
    - created_at: Timestamp when record was created
    - updated_at: Timestamp when record was last modified
    """

    __abstract__ = True

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )
