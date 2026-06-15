from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums.errors import ErrorCategory, ErrorField, ErrorReason
from app.core.error_handling.error_builder import ErrorDetailBuilder
from app.core.exceptions.custom_exceptions import ConflictException
from app.core.utils.db_validators import email_exists, phone_exists


async def check_contact_info_uniqueness(
    session: AsyncSession, email: str, phone: str
) -> None:
    if await email_exists(session, email):
        raise ConflictException(
            details={
                ErrorField.EMAIL: [
                    ErrorDetailBuilder.create(
                        ErrorCategory.VALIDATION,
                        ErrorField.EMAIL,
                        ErrorReason.CONFLICT,
                        "User account with this email already exists. Please enter another email or log in.",
                    )
                ]
            }
        )
    if await phone_exists(session, phone):
        raise ConflictException(
            details={
                ErrorField.PHONE: [
                    ErrorDetailBuilder.create(
                        ErrorCategory.VALIDATION,
                        ErrorField.PHONE,
                        ErrorReason.CONFLICT,
                        "User account with this email already exists. "
                        "Please enter another email or log in.",
                    )
                ]
            }
        )
