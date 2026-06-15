from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.db.database import async_session_local


async def get_cities_by_prefix(prefix: str) -> list[str]:
    sql = text(
        """
        SELECT DISTINCT "City"
        FROM "postal_codes"
        WHERE LOWER("City") LIKE :prefix
        ORDER BY "City"
    """
    )

    try:
        async with async_session_local() as session:
            result = await session.execute(
                sql,
                {"prefix": f"{prefix.lower()}%"},
            )
            cities = list(result.scalars().all())

    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred",
        )

    if not cities:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No cities found for the given prefix",
        )

    return cities
