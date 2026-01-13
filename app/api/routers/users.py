from fastapi import APIRouter, Header, HTTPException, Body
from fastapi.responses import JSONResponse
from starlette import status
from app.api.schemas.user_address_schema import AddressInfo

from app.api.services.user_address_service import (
    save_temp_address,
    get_temp_address,
    validate_postal_matches_city,
)

router = APIRouter(prefix="/users", tags=["users"])


ERROR_MESSAGES = {
    "validation.city": "Invalid city name",
    "validation.street": "Invalid street name",
    "validation.houseNumber": "Invalid house number",
    "validation.apartment": "Invalid flat number",
    "validation.postalCode.format": "Wrong postal code format",
    "validation.postalCode.mismatch": "Invalid postal code for this city",
}


@router.get("/registration/address")
async def load_address(
    step_session_id: str = Header(..., alias="step-session-id")
):
    data = await get_temp_address(step_session_id)
    return {"address": data}


@router.post("/registration/address")
async def submit_address(
    body: AddressInfo = Body(
        ...,
        example={
            "registration": {
                "street": "Świętokrzyska",
                "house_number": "13/21",
                "apartment": "24A",
                "country": "Poland",
                "postal_code": "00-002",
                "city": "Warszawa"
            },
            "billing": {
                "street": "Świętokrzyska",
                "house_number": "13/21",
                "apartment": "34A",
                "country": "Poland",
                "postal_code": "85-150",
                "city": "Bydgoszcz"
            },
            "billing_same_as_registration": False
        }
    ),
    step_session_id: str = Header(..., alias="step-session-id"),
):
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
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "code": "VALIDATION_ERROR",
                "message": "Validation failed",
                "details": validation_errors
            }
        )

    await save_temp_address(step_session_id, body)

    return {"status": "ok"}