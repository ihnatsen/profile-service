import json
from app.core.redis import redis_client
from app.api.modules.address_service.user_address_schema import AddressInfo
from app.core.config import settings
from app.db.database import async_session_local
from sqlalchemy import text
from fastapi import HTTPException

async def save_temp_address(session_id: str, data: AddressInfo) -> None:
    key = f"registration:{session_id}:address"
    await redis_client.set(key, data.model_dump_json(), ex=settings.SESSION_EXPIRE_SECONDS)


async def get_temp_address(session_id: str) -> AddressInfo | None:
    key = f"registration:{session_id}:address"
    raw = await redis_client.get(key)
    if not raw:
        return None
    return AddressInfo.model_validate(json.loads(raw))


async def clear_temp_address(session_id: str) -> None:
    key = f"registration:{session_id}:address"
    await redis_client.delete(key)

async def validate_postal_matches_city(Type: str,postal: str, city: str):
    query = text("""
        SELECT COUNT(*) 
        FROM "postal_codes"
        WHERE "Postal_Code" = :postal
          AND "City" = :city
    """)

    async with async_session_local() as session:
        result = await session.execute(query, {"postal": postal, "city": city})
        count = result.scalar()

    if count == 0:
        raise HTTPException(
            status_code=200,
            detail=f"Postal code '{postal}' for {Type} address does not match city '{city}'"
        )
