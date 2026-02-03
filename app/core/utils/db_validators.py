"""
Database validation utilities.

Contains helper functions for checking existence of records in database.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.registration.models import User


async def passport_exists(
    session: AsyncSession,
    passport_id: str,
) -> bool:
    """
    Check if passport ID already exists in database.

    Args:
        session: Database session
        passport_id: Passport ID to check

    Returns:
        True if passport exists, False otherwise
    """
    stmt = select(User.id).where(User.passport_id == passport_id)
    result = await session.execute(stmt)
    return result.scalar() is not None
