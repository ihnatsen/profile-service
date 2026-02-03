from app.core.mappers.contact_error import build_error
from app.registration.exceptions import ValidationError
from app.registration.models.repository import UserRepository
from app.registration.helpers.contact_info_validators import validate_phone, validate_email
from app.core.enums.contact_enum import ErrorCode


class ValidationService:
    def __init__(self, repo: UserRepository) -> None:
        self.repo = repo

    async def validate_contact(self, email: str, phone: str) -> None:
        errors: dict = {}

        try:
            email = await validate_email(email)
        except ValidationError as e:
            errors.update(e.details)

        try:
            phone = await validate_phone(phone)
        except ValidationError as e:
            errors.update(e.details)

        if errors:
            raise ValidationError(
                code=ErrorCode.VALIDATION_ERROR,
                message="Validation failed",
                details=errors,
            )

        if await self.repo.exists_by_email(email):
            error = build_error("validation.email.conflict")
            errors["email"] = [error]

        if await self.repo.exists_by_phone(phone):
            error = build_error("validation.phone.conflict")
            errors["phone"] = [error]

        if errors:
            raise ValidationError(
                code=ErrorCode.VALIDATION_ERROR,
                message="Validation failed",
                details=errors,
            )
