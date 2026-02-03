import logging
from typing import Dict
from app.registration.schemas.contact_info.request import ContactInfoRequest
from app.registration.models.repository import ContactRepo
from app.registration.exceptions import ContactStorageError, ContactNotFoundError


logger = logging.getLogger(__name__)

class ContactService:
    TTL = 900  # 15 minutes
    def __init__(self) -> None:
        self.repo = ContactRepo()
    async def save(self, identifier: str, data: ContactInfoRequest) -> None:
        """Save registration info in repo with TTL."""
        key = f"registration:{identifier}"
        try:
            await self.repo.store_contact(key, data.model_dump(), ttl=self.TTL)
        except ContactStorageError:
            logger.exception("Failed to save registration info for %s", identifier)
            raise

    async def get(self, identifier: str) -> Dict:
        """Fetch registration info by identifier."""
        key = f"registration:{identifier}"
        try:
            result = await self.repo.get_contact(key)
        except ContactStorageError:
            logger.exception("Failed to fetch registration info for %s", identifier)
            raise
        if not result:
            raise ContactNotFoundError("Contact info not found or expired")

        return result

    async def delete(self, identifier: str) -> None:
        """Delete registration info by identifier. Logs warning if fails."""
        key = f"registration:{identifier}"
        try:
            await self.repo.delete_contact(key)
        except ContactStorageError:
            logger.warning("Failed to delete registration info for %s", identifier)