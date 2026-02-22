from pydantic import BaseModel
from app.api.schemas.user_address_schema import AddressInfo


class AddressResponse(BaseModel):
    address: AddressInfo | None


class AddressSubmitResponse(BaseModel):
    status: str