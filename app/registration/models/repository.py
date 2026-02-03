import json
from typing import Optional, Dict, Any, Protocol
from pydantic import EmailStr
from app.registration.exceptions import ContactStorageError


class ContactRepo:
    def __init__(self) -> None:
        self.storage: dict[str, str] = {}

    async def store_contact(self, key: str, data: Dict[str, Any], ttl: int) -> None:
        """
        Store registration info as JSON string.
        Note: `ttl` is currently unused.
        """
        try:
            self.storage[key] = json.dumps(data)
        except Exception as e:
            raise ContactStorageError(f"Could not store registration info: {e}") from e

    async def get_contact(self, key: str) -> Optional[Dict[str, Any]]:
        try:
            raw = self.storage.get(key)
            return json.loads(raw) if raw else None
        except Exception as e:
            raise ContactStorageError(f"Could not fetch registration info: {e}") from e

    async def delete_contact(self, key: str) -> None:
        try:
            self.storage.pop(key, None)
        except Exception as e:
            raise ContactStorageError(f"Could not delete registration info: {e}") from e


class UserRepository(Protocol):
    async def exists_by_email(self, email: EmailStr) -> bool: ...
    async def exists_by_phone(self, phone: str) -> bool: ...


class FakeUserRepo(UserRepository):
    CONTACTS = [
        {"email": "existing@example.com", "phone": "+447555912345"},
        {"email": "test@domain.com", "phone": "+491234567890"},
    ]

    @staticmethod
    def _normalize_phone(phone: str) -> str:
        return "+" + "".join(c for c in phone if c.isdigit())

    async def exists_by_email(self, email: EmailStr) -> bool:
        normalized = email.lower()
        return any(c["email"].lower() == normalized for c in self.CONTACTS)

    async def exists_by_phone(self, phone: str) -> bool:
        normalized = self._normalize_phone(phone)
        return any(
            self._normalize_phone(c["phone"]) == normalized
            for c in self.CONTACTS
        )
