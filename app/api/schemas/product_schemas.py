from datetime import date
from decimal import Decimal
from enum import Enum
from uuid import UUID

from app.auth.schemas.base import CamelModel


class AccountType(str, Enum):
    STUDENT = "student_account"
    MY_FIRST = "my_first_account"
    CURRENT = "current_account"


class AccountStatus(str, Enum):
    ACTIVE = "active"
    PENDING_CLOSURE = "pending_closure"
    CLOSED = "closed"


class CardType(str, Enum):
    PREMIUM = "premium"
    VIRTUAL = "virtual"
    STANDARD = "standard"


class DepositStatus(str, Enum):
    ACTIVE = "active"
    CLOSED = "closed"


class LoanType(str, Enum):
    CONSUMER = "consumer_loan"
    MORTGAGE = "mortgage_loan"


class LoanStatus(str, Enum):
    ACTIVE = "active"
    IN_REVIEW = "in_review"


class AccountResponse(CamelModel):
    id: UUID
    account_type: AccountType
    nickname: str | None = None
    currency: str
    balance: Decimal
    status: AccountStatus
    last_digits: str


class CardResponse(CamelModel):
    id: UUID
    card_type: CardType
    balance: Decimal
    currency: str
    last_digits: str
    expiry_date: str  # MM/YY
    payment_system: str


class DepositResponse(CamelModel):
    id: UUID
    name: str
    status: DepositStatus
    currency: str
    valid_until: date
    available_funds: Decimal


class LoanResponse(CamelModel):
    id: UUID
    loan_type: LoanType
    loan_number: str
    status: LoanStatus
    currency: str
    amount: Decimal
    period_months: int
    end_of_term: date | None = None
    left_to_repay: Decimal | None = None


class ProductsResponse(CamelModel):
    accounts: list[AccountResponse] = []
    cards: list[CardResponse] = []
    deposits: list[DepositResponse] = []
    loans: list[LoanResponse] = []
