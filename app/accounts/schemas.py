from typing import List

from pydantic import BaseModel


class AccountResponse(BaseModel):
    accountName: str
    productName: str
    status: str
    accountNumber: str
    availableFunds: float
    currency: str


class AccountListResponse(BaseModel):
    accounts: List[AccountResponse]
