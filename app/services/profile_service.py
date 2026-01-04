"""
Profile Service Layer.

Encapsulates business logic for profile creation and management.
Separates view layer (routes) from business logic (DB operations, password generation).
"""

import secrets
import string
from datetime import datetime, timedelta
from typing import Dict, Any

from fastapi import HTTPException
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.models import User, AuthCredential, Consent, ProfileType


class ProfileService:
    """Service for handling profile business logic."""

    def __init__(self):
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.temp_password_length = 12
        self.temp_password_hours = 24

    def _generate_temporary_password(self) -> str:
        """Generate secure random temporary password."""
        return "".join(
            secrets.choice(string.ascii_letters + string.digits)
            for _ in range(self.temp_password_length)
        )

    def _hash_password(self, password: str) -> str:
        """Hash password using bcrypt."""
        return self.pwd_context.hash(password)

    async def create_temporary_profile(
        self,
        email: str,
        phone: str,
        consents: list[Dict[str, Any]],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """
        Create temporary user profile with 24-hour password.

        Implements US 1.1.5 Scenario 2: Visitor accepts banking agreement.

        Args:
            email: User email address
            phone: User phone number
            consents: List of consent dictionaries with consent_type
            db: Database session

        Returns:
            Dictionary with user_id, email, temporary_password, expires_at

        Raises:
            HTTPException 400: Email already registered
        """
        # Check existing user
        result = await db.execute(select(User).where(User.email == email))
        if result.scalar_one_or_none():
            raise HTTPException(400, "Email already registered")

        # Create user with temporary profile
        user = User(
            email=email,
            phone=phone,
            profile_type=ProfileType.TEMPORARY,
        )
        db.add(user)
        await db.flush()

        # Generate temporary password
        temp_pass = self._generate_temporary_password()
        temp_hash = self._hash_password(temp_pass)
        expires_at = datetime.utcnow() + timedelta(hours=self.temp_password_hours)

        # Create credentials
        cred = AuthCredential(
            user_id=user.id,
            temporary_password_hash=temp_hash,
            temporary_expires_at=expires_at,
        )
        db.add(cred)

        # Create consents
        for consent in consents:
            db.add(Consent(user_id=user.id, consent_type=consent.get("consent_type")))

        await db.commit()

        return {
            "user_id": int(user.id),
            "email": str(user.email),
            "temporary_password": temp_pass,
            "expires_at": expires_at,
        }


# Singleton instance
profile_service = ProfileService()
