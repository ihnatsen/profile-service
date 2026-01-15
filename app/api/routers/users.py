from fastapi import APIRouter, Header, Body
from starlette import status
from app.api.schemas.user_address_schema import AddressInfo
from app.api.schemas.user_response_schema import (
    AddressResponse,
    AddressSubmitResponse,
)
from app.api.services.user_address_service import (
    get_temp_address,
    validate_and_save_address,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/registration/address",
    response_model=AddressResponse,
    status_code=status.HTTP_200_OK,
)
async def load_address(
    step_session_id: str = Header(..., alias="step-session-id")
) -> AddressResponse:
    data = await get_temp_address(step_session_id)
    return AddressResponse(address=data)


@router.post(
    "/registration/address",
    response_model=AddressSubmitResponse,
    status_code=status.HTTP_200_OK,
)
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
) -> AddressSubmitResponse:
    await validate_and_save_address(step_session_id, body)
    return AddressSubmitResponse(status="ok")