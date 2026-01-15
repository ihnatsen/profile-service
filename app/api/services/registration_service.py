from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.profile_model import Profile

async def passport_exists(
    session: AsyncSession,
    passport_id: str,
) -> bool:
    stmt = select(Profile.id).where(
        Profile.passport_id == passport_id
    )
    result = await session.execute(stmt)
    return result.scalar() is not None