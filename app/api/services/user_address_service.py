import json
import unicodedata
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
    """
    Check that the given postal code belongs to the provided city.
    """
    if not postal or not city:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="validation.postalCode.mismatch",
        )

    postal_norm = (postal or "").strip()
    city_input = (city or "").strip()

    def _normalize(s: str) -> str:
        s = (s or "").strip().lower()
        s = unicodedata.normalize("NFKD", s)
        return "".join(ch for ch in s if not unicodedata.combining(ch))

    city_norm = _normalize(city_input)

    query = text(
        """
        SELECT DISTINCT "City"
        FROM "postal_codes"
        WHERE LOWER("Postal_Code") = LOWER(:postal)
    """
    )

    async with async_session_local() as session:
        result = await session.execute(query, {"postal": postal_norm})
        rows = result.scalars().all()

    if not rows:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="validation.postalCode.mismatch",
        )

    db_cities_norm = {_normalize(r) for r in rows}
    if city_norm not in db_cities_norm:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="validation.postalCode.mismatch",
        )


def _collect_address_error(
    e: HTTPException, prefix: str, errors: dict
) -> None:
    detail = getattr(e, "detail", None)
    if detail == "validation.city":
        errors[f"{prefix}.city"] = {
            "key": "validation.city",
            "message": ERROR_MESSAGES["validation.city"],
        }
    else:
        errors[f"{prefix}.postalCode"] = {
            "key": "validation.postalCode.mismatch",
            "message": ERROR_MESSAGES["validation.postalCode.mismatch"],
        }


async def _validate_billing_address(body: AddressInfo, errors: dict) -> None:
    bill = body.billing_address
    if bill is None:
        return
    if not ((bill.postal_code or "").strip() or (bill.city or "").strip()):
        return
    try:
        await validate_postal_matches_city("Billing", bill.postal_code, bill.city)
    except HTTPException as e:
        _collect_address_error(e, "billingAddress", errors)


async def validate_and_save_address(body: AddressInfo) -> None:
    validation_errors: dict[str, dict] = {}

    try:
        await validate_postal_matches_city(
            "Registration",
            body.registration_address.postal_code,
            body.registration_address.city,
        )
    except HTTPException as e:
        _collect_address_error(e, "registrationAddress", validation_errors)

    if not body.billing_same_as_registration:
        await _validate_billing_address(body, validation_errors)

    if validation_errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation fails",
                "details": validation_errors,
            },
        )
