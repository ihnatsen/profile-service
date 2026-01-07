from fastapi import APIRouter, Header, HTTPException, Body
from app.api.modules.address_service.user_address_schema import AddressInfo

from app.api.modules.address_service.user_address_service import (
    save_temp_address,
    get_temp_address,
    validate_postal_matches_city,
)

router = APIRouter(prefix="/users", tags=["users"])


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

    await validate_postal_matches_city(
        "Registration",
        body.registration.postal_code,
        body.registration.city,
    )

    if not body.billing_same_as_registration:
        if body.billing is None:
            raise HTTPException(422, "Billing address is missing")

        await validate_postal_matches_city(
            "Billing",
            body.billing.postal_code,
            body.billing.city,
        )

    await save_temp_address(step_session_id, body)

    return {"status": "ok"}
