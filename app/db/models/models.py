import enum
from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Date,
    ForeignKey,
    Enum,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.db.models.base import Base


class ProfileType(str, enum.Enum):
    TEMPORARY = "TEMPORARY"
    PERMANENT = "PERMANENT"


class ConsentType(str, enum.Enum):
    BANKING_AGREEMENT = "BANKING_AGREEMENT"
    PRIVACY_POLICY = "PRIVACY_POLICY"
    TERMS_AND_CONDITIONS = "TERMS_AND_CONDITIONS"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(320), nullable=False, unique=True)
    phone = Column(String(32), nullable=False)
    profile_type: Column[ProfileType] = Column(
        Enum(ProfileType, name="profile_type_enum"),
        nullable=False,
        default=ProfileType.TEMPORARY,
    )
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    # Personal info
    first_name = Column(String(30))
    last_name = Column(String(30))
    middle_name = Column(String(30))
    passport_id = Column(String(20), unique=True, index=True)
    birth_date = Column(Date)

    auth_credential = relationship("AuthCredential", back_populates="user")
    consents = relationship("Consent", back_populates="user")


class AuthCredential(Base):
    __tablename__ = "auth_credentials"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    temporary_password_hash = Column(String(512))
    temporary_expires_at = Column(DateTime(timezone=True))
    permanent_password_hash = Column(String(512))

    user = relationship("User", back_populates="auth_credential")


class Consent(Base):
    __tablename__ = "consents"
    __table_args__ = (UniqueConstraint("user_id", "consent_type"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    consent_type: Column[ConsentType] = Column(
        Enum(ConsentType, name="consent_type_enum")
    )
    accepted_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    user = relationship("User", back_populates="consents")
