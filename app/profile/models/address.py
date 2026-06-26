"""
Address model for profile-service.

Stores registration and billing addresses linked to a User.
"""

from uuid import UUID

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db.base import BaseModel
from app.core.enums.profile_enums import AddressType


class Address(BaseModel):
    __tablename__ = "addresses"

    # Use Postgres ENUM type mapped to AddressType. SQLAlchemy will
    # automatically map DB values to AddressType members.
    address_type: Mapped[AddressType] = mapped_column(
        SAEnum(AddressType, name="address_type_enum"),
        nullable=False,
    )

    street: Mapped[str] = mapped_column(String(255), nullable=False)
    house_number: Mapped[str] = mapped_column(String(50), nullable=False)
    apartment: Mapped[str | None] = mapped_column(String(50), nullable=True)
    country: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default="Poland"
    )
    postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    user = relationship("User", back_populates="addresses")
