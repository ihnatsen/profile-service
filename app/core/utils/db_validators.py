from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.profile.models import User


async def passport_exists(
    session: AsyncSession,
    passport_id: str,
) -> bool:
    stmt = select(User.id).where(User.passport_id == passport_id)
    result = await session.execute(stmt)
    return result.scalar() is not None


async def email_exists(
    session: AsyncSession,
    email: str,
) -> bool:
    stmt = select(User.id).where(User.email == email)
    result = await session.execute(stmt)
    return result.scalar() is not None


async def phone_exists(
    session: AsyncSession,
    phone: str,
) -> bool:
    stmt = select(User.id).where(User.phone == phone)
    result = await session.execute(stmt)
    return result.scalar() is not None
