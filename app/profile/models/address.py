"""
Address model for profile-service.

Stores registration and billing addresses linked to a User.
"""

from sqlalchemy import Column, String, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from uuid import UUID
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.core.db.base import BaseModel
from app.core.enums.profile_enums import AddressType


class Address(BaseModel):
    __tablename__ = "addresses"

    address_type: Mapped[str] = mapped_column(
        Enum(
            AddressType,
            name="address_type_enum",
            # use enum member values as the database literals
            values_callable=lambda enum: [e.value for e in enum],
        ),
        nullable=False,
    )

    street = Column(String(255), nullable=False)
    house_number = Column(String(50), nullable=False)
    apartment = Column(String(50))
    country = Column(String(64), nullable=False, default="Poland")
    postal_code = Column(String(20), nullable=False)
    city = Column(String(100), nullable=False)

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    user = relationship("User", back_populates="addresses")
