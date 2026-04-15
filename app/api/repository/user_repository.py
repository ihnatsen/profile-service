from datetime import datetime
from sqlalchemy import select
from uuid import UUID
from app.profile.models import User, AuthCredential
from app.core.exceptions.custom_exceptions import NotFoundException


class UserRepository:
    def __init__(self, db):
        self.db = db

    async def get_by_email(self, email: str):
        """Return user by email or None."""
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def update_temporary_password(
        self,
        user_id: UUID,
        hashed_password: str,
        expires_at: datetime
    ) -> User:
        """
        Update user's temporary password.

        Args:
            user_id: User's UUID
            hashed_password: New hashed temporary password
            expires_at: Expiration datetime

        Returns:
            Updated user object

        Raises:
            UserNotFoundError: If user not found
        """
        user = await self.db.get(User, user_id)

        if not user:
            raise NotFoundException(details=None)

        # Try to fetch existing AuthCredential for the user
        result = await self.db.execute(
            select(AuthCredential).where(AuthCredential.user_id == user_id)
        )
        credential = result.scalar_one_or_none()

        if credential is None:
            # Create new credential row
            credential = AuthCredential(
                user_id=user_id,
                temporary_password_hash=hashed_password,
                temporary_expires_at=expires_at,
            )
            self.db.add(credential)
        else:
            credential.temporary_password_hash = hashed_password
            credential.temporary_expires_at = expires_at

        # Commit and refresh the user to return the latest state
        await self.db.commit()
        await self.db.refresh(user)

        return user
