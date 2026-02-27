from datetime import datetime, timedelta, timezone
from pydantic import EmailStr
from sqlalchemy import select
from app.core.db.deps import get_db


class UserRepository:
    def __init__(self, db):
        self.db = db

    async def update_temporary_password(
        self,
        user_id: UUID,
        hashed_password: str,
        expires_at: datetime
    ):
        user = await self.db.get(User, user_id)

        if not user:
            raise UserNotFoundError()

        user.temp_password_hash = hashed_password
        user.temp_password_expires_at = expires_at
