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

    This is a strict, DB-backed check: we query the `postal_codes`
    table for all distinct city names associated with the provided
    postal code, normalize both sides and require an exact match.

    Errors raised:
      - detail == "validation.postalCode.mismatch" when the postal
        code is not present in the DB (or input is empty),
      - detail == "validation.city" when the postal exists but the
        provided city does not match any DB city for that postal code.
    """

    if not postal or not city:
        # Missing postal code OR city — treat as a postal-code mismatch
        # so the caller can attach the error to the postalCode field.
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="validation.postalCode.mismatch",
        )

    postal_norm = (postal or "").strip()
    city_input = (city or "").strip()

    def _normalize(s: str) -> str:
        """Normalize a string for comparison.

        Steps: strip, lower-case, apply NFKD normalization and remove
        combining (diacritic) characters. This makes comparisons like
        "Łódź" -> "lodz" possible when matching against DB values.
        """

        s = (s or "").strip().lower()
        s = unicodedata.normalize("NFKD", s)
        return "".join(ch for ch in s if not unicodedata.combining(ch))

    city_norm = _normalize(city_input)

    # Query DB for all distinct cities that match the given postal code.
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

    # Postal code not found -> postalCode mismatch
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="validation.postalCode.mismatch",
        )

    # Normalize DB city names and require an exact normalized match.
    # This enforces strict DB-only matching: exonyms like 'Warsaw'
    # will not match 'Warszawa' unless the DB contains 'Warsaw'.
    db_cities_norm = {_normalize(r) for r in rows}
    if city_norm not in db_cities_norm:
        # City provided by user is not in the DB list for that postal
        # code — report an invalid city so the frontend can mark the
        # city field specifically.
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="validation.city",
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
    except HTTPException as e:
        # If the validator signalled that the city itself is invalid
        # (detail == "validation.city"), attach the error to the
        # registrationAddress.city field so the frontend shows
        # "Invalid city name". Otherwise, use the postalCode mismatch
        # error as before.
        detail = getattr(e, "detail", None)
        if detail == "validation.city":
            validation_errors["registrationAddress.city"] = {
                "key": "validation.city",
                "message": ERROR_MESSAGES["validation.city"],
            }
        else:
            validation_errors["registrationAddress.postalCode"] = {
                "key": "validation.postalCode.mismatch",
                "message": ERROR_MESSAGES["validation.postalCode.mismatch"],
            }

    # Validate billing address if needed
    if not body.billing_same_as_registration:
        bill = getattr(body, "billing", None)
        # Only validate billing when user provided billing fields; if billing
        # is omitted entirely, that's acceptable (user may choose not to
        # supply a separate billing address).
        if bill is not None and (
            (getattr(bill, "postal_code", None) or "").strip()
            or (getattr(bill, "city", None) or "").strip()
        ):
            try:
                await validate_postal_matches_city(
                    "Billing",
                    bill.postal_code,
                    bill.city,
                )
            except HTTPException as e:
                detail = getattr(e, "detail", None)
                if detail == "validation.city":
                    validation_errors["billingAddress.city"] = {
                        "key": "validation.city",
                        "message": ERROR_MESSAGES["validation.city"],
                    }
                else:
                    validation_errors["billingAddress.postalCode"] = {
                        "key": "validation.postalCode.mismatch",
                        "message": ERROR_MESSAGES["validation.postalCode.mismatch"],
                    }

    # If there are validation errors, return them
    if validation_errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation failed",
                "details": validation_errors,
            },
        )

    # Only persist temporary address to Redis when a valid session_id is
    # provided by the client. Server-side flows (where session_id may be
    # an empty string) should not attempt to connect to Redis.
    if session_id:
        await save_temp_address(session_id, body)
