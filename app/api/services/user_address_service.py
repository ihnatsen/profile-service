import json
from fastapi import HTTPException
from starlette import status
from sqlalchemy import text

from app.core.redis import redis_client
from app.api.schemas.user_address_schema import AddressInfo
from app.core.config import settings
from app.core.db.database import async_session_local
from app.core.mappers.error import ERROR_MESSAGES


async def save_temp_address(session_id: str, data: AddressInfo) -> None:
    key = f"registration:{session_id}:address"
    await redis_client.set(
        key, data.model_dump_json(), ex=settings.session_expire_seconds
    )


async def get_temp_address(session_id: str) -> AddressInfo | None:
    key = f"registration:{session_id}:address"
    raw = await redis_client.get(key)
    if not raw:
        return None
    return AddressInfo.model_validate(json.loads(raw))


async def clear_temp_address(session_id: str) -> None:
    key = f"registration:{session_id}:address"
    await redis_client.delete(key)


async def validate_postal_matches_city(
    address_type: str, postal: str, city: str
) -> None:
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
            status_code=status.HTTP_200_OK,
            detail=f"Postal code '{postal}' for {address_type} address does not match city '{city}'"
        )


async def validate_and_save_address(
    session_id: str, body: AddressInfo
) -> None:
    """
    Business logic for validating addresses and saving to Redis.
    """
    validation_errors = {}

    # Validate postal code matches city for registration address
    try:
        await validate_postal_matches_city(
            "Registration",
            body.registration.postal_code,
            body.registration.city,
        )
    except HTTPException:
        validation_errors["registrationAddress.postalCode"] = {
            "key": "validation.postalCode.mismatch",
            "message": ERROR_MESSAGES["validation.postalCode.mismatch"]
        }

    # Validate billing address if needed
    if not body.billing_same_as_registration:
        if body.billing is None:
            validation_errors["billingAddress"] = {
                "key": "validation.billing.missing",
                "message": "Billing address is missing"
            }
        else:
            try:
                await validate_postal_matches_city(
                    "Billing",
                    body.billing.postal_code,
                    body.billing.city,
                )
            except HTTPException:
                validation_errors["billingAddress.postalCode"] = {
                    "key": "validation.postalCode.mismatch",
                    "message": ERROR_MESSAGES["validation.postalCode.mismatch"]
                }

    # If there are validation errors, return them
    if validation_errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation failed",
                "details": validation_errors
            }
        )

    await save_temp_address(session_id, body)