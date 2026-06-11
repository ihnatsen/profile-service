from sqlalchemy import Column, String, Numeric, DateTime, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID  
from sqlalchemy.sql import func

from app.core.db.database import Base


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, autoincrement=True)

    user_id = Column(
        UUID(as_uuid=True), 
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    name = Column(String, nullable=False)
    product_name = Column(String, nullable=False)
    status = Column(String, nullable=False)

    account_number = Column(String, nullable=False)
    balance = Column(Numeric, nullable=False)
    currency = Column(String, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )