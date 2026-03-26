from fastapi import APIRouter, Body
from starlette import status
from app.api.schemas.user_address_schema import AddressInfo
from app.api.schemas.user_response_schema import AddressSubmitResponse
from app.api.services.user_address_service import validate_and_save_address

router = APIRouter(prefix="/registration")


@router.post(
    "/address",
    response_model=AddressSubmitResponse,
    status_code=status.HTTP_200_OK,
)
async def submit_address(
    body: AddressInfo = Body(..., example={
        "registrationAddress": {
            "street": "Centralna",
            "houseNumber": "10A",
            "apartment": "4B",
            "country": "Poland",
            "postalCode": "00-001",
            "city": "Warszawa",
            "type": "registration"
        },
        "billingAddress": {
            "street": "Centralna",
            "houseNumber": "10A",
            "apartment": "4B",
            "country": "Poland",
            "postalCode": "00-001",
            "city": "Warszawa",
            "type": "registration"
        },
        "billingSameAsRegistration": True
    }),
) -> AddressSubmitResponse:
    # Set type properly
    body.registrationAddress.type = "registration"
    if body.billingAddress:
        body.billingAddress.type = (
            "registration" if body.billingSameAsRegistration else "billing"
        )

    await validate_and_save_address(body)
    return AddressSubmitResponse(status="ok")