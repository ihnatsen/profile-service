import logging
from typing import Dict
from app.contact.schemas.request import ContactInfoRequest
from app.contact.models.repository import ContactRepo
from app.contact.exceptions import ContactStorageError, ContactNotFoundError


logger = logging.getLogger(__name__)

class ContactService:
    TTL = 900  # 15 minutes
    def __init__(self) -> None:
        self.repo = ContactRepo()
    async def save(self, identifier: str, data: ContactInfoRequest) -> None:
        """Save contact info in repo with TTL."""
        key = f"contact:{identifier}"
        try:
            await self.repo.store_contact(key, data.model_dump(), ttl=self.TTL)
        except ContactStorageError:
            logger.exception("Failed to save contact info for %s", identifier)
            raise

    async def get(self, identifier: str) -> Dict:
        """Fetch contact info by identifier."""
        key = f"contact:{identifier}"
        try:
            result = await self.repo.get_contact(key)
        except ContactStorageError:
            logger.exception("Failed to fetch contact info for %s", identifier)
            raise
        if not result:
            raise ContactNotFoundError("Contact info not found or expired")

        return result

    async def delete(self, identifier: str) -> None:
        """Delete contact info by identifier. Logs warning if fails."""
        key = f"contact:{identifier}"
        try:
            await self.repo.delete_contact(key)
        except ContactStorageError:
            logger.warning("Failed to delete contact info for %s", identifier)