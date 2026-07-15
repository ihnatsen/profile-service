from datetime import datetime
from uuid import UUID

from app.auth.schemas.base import CamelModel


class AccountClosureRequestedNotification(CamelModel):
    event_id: UUID
    closure_request_id: UUID
    account_id: UUID
    user_id: UUID
    requested_at: datetime
    expires_at: datetime
