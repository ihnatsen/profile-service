"""
User model for profile service.
"""

from sqlalchemy import Column, String, Date, Enum
<<<<<<< HEAD
<<<<<<< HEAD
=======
# UUID default is provided by BaseModel in app.core.db.base
# (no need to import PG_UUID or uuid4 here)
>>>>>>> 85e7c40 (fixed failing pipeline)
=======
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from uuid import uuid4
>>>>>>> 76e6fb7 (PRETTY02-603/changes_in_model)
from sqlalchemy.orm import relationship

from app.core.enums.profile_enums import ProfileType
from app.core.db.base import BaseModel


class User(BaseModel):
    """User table with profile information."""

    __tablename__ = "users"

<<<<<<< HEAD
<<<<<<< HEAD
=======
    # Ensure id default if creating directly (inherits BaseModel default)
    #
    # Example (inherited from BaseModel):
    # id = Column(
    #     PG_UUID(as_uuid=True), primary_key=True, default=uuid4
    # )  # inherited

>>>>>>> 85e7c40 (fixed failing pipeline)
=======
    # Ensure id default if creating directly (inherits BaseModel default)
    # id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)  # inherited

>>>>>>> 76e6fb7 (PRETTY02-603/changes_in_model)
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
