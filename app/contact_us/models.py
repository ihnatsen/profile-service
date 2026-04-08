from __future__ import annotations

from sqlalchemy import Boolean, Column, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.core.db.base import BaseModel


class CustomerInquiry(BaseModel):
    __tablename__ = "customer_inquiries"

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    user_name = Column(String(120), nullable=False)
    user_email = Column(String(255), nullable=False, index=True)
    subject = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)

    marketing_consent = Column(Boolean, nullable=False, default=False)


class MarketingSubscription(BaseModel):
    __tablename__ = "marketing_subscriptions"

    email = Column(String(255), nullable=False, unique=True, index=True)
