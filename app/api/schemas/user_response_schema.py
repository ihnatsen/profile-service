from app.api.schemas.user_address_schema import AddressInfo
from app.auth.schemas.base import CamelModel


class AddressResponse(CamelModel):
    address: AddressInfo | None


class AddressSubmitResponse(CamelModel):
    status: str
