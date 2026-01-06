# import json
# from app.core.redis import redis_client
# from app.schemas.user_address import AddressInfo
# from app.core.config import settings


# async def save_temp_address(session_id: str, data: AddressInfo) -> None:
#     key = f"registration:{session_id}:address"
#     await redis_client.set(
#         key, data.model_dump_json(), ex=settings.SESSION_EXPIRE_SECONDS
#     )


# async def get_temp_address(session_id: str) -> AddressInfo | None:
#     key = f"registration:{session_id}:address"
#     raw = await redis_client.get(key)
#     if not raw:
#         return None
#     return AddressInfo.model_validate(json.loads(raw))


# async def clear_temp_address(session_id: str) -> None:
#     key = f"registration:{session_id}:address"
#     await redis_client.delete(key)
