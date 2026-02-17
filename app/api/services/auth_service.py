from pydantic import EmailStr
from app.logger import logger
from app.enums.user_enums import UserErrorCode
from botocore.exceptions import ClientError, ParamValidationError  # type: ignore
from app.infrastructure.aws.cognito_services import (
    admin_create_user_async,
    user_set_password_async,
    initiate_auth_async,
)
from app.infrastructure.aws.email_service import email_service
from app.templates.email_template import temporary_password_template
from app.core.utils.user_utils import generate_auth_password
from datetime import datetime, timezone, timedelta
from app.api.user.validators import (
    validate_password,
    validation,
    PasswordValidationError,
)
from app.core.exceptions.custom_exceptions import (
    UnauthorizedException,
    NotFoundException,
    ValidationException,
)
from app.core.error_handling.error_builder import ErrorDetailBuilder
from app.core.enums.errors import ErrorField, ErrorReason, ErrorCategory


class AuthService:
    """
    Service for user authentication and password management.

    Handles:
    - Creating users with temporary passwords
    - Sending temporary password emails
    - Authenticating users
    - Setting new permanent passwords
    """

    @staticmethod
    async def create_user_with_temporary_password(email: EmailStr) -> str:
        # Generate temporary password
        try:
            password = await generate_auth_password()
        except Exception as e:
            logger.exception(f"Failed to generate password: {e}")
            raise RuntimeError("Failed to generate temporary password")

        # Creating the user in AWS Cognito
        try:
            await admin_create_user_async(password, email)
        except ClientError as e:
            if e.response["Error"]["Code"] == UserErrorCode.USERNAME_EXISTS:
                logger.warning(f"User already exists: {email}")
                raise ValueError("User already exists")
            logger.exception(f"Cognito error: {e}")
            raise RuntimeError("Failed to create user in Cognito")

        logger.info(f"User {email} created with temporary password")
        return password

    @staticmethod
    # Creating the letter
    async def send_temporary_password_email(email: EmailStr, password: str):
        # Sending the letter
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=24)).strftime(
            "%Y-%m-%d %H:%M UTC"
        )
        try:
            subject, text, html = await temporary_password_template(
                expires_at, password
            )
            await email_service.async_send_email(
                to=email, subject=subject, text=text, html=html
            )
        except ClientError as e:
            error_msg = e.response.get("Error", {}).get("Message", str(e))
            logger.exception(f"SES email sending failure for {email}: {error_msg}")
            raise RuntimeError(f"Failed to send email: {error_msg}")
        except Exception as e:
            logger.exception(f"Unexpected error while sending email: {e}")
            raise RuntimeError("Failed to send email")

    @staticmethod
    async def authenticate_user(email: EmailStr, temporary_password: str):
        try:
            return await initiate_auth_async(email, temporary_password)
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code == UserErrorCode.USER_NOT_AUTHORIZED:
                raise UnauthorizedException(
                    details={
                        ErrorField.CREDENTIALS: [
                            ErrorDetailBuilder.create(
                                ErrorCategory.UNAUTHORIZED,
                                ErrorField.CREDENTIALS,
                                ErrorReason.INVALID_CREDENTIALS,
                                "Email or password is incorrect",
                            ),
                        ]
                    }
                )
            elif code == UserErrorCode.USER_NOT_FOUND:
                raise UnauthorizedException(
                    details={
                        ErrorField.CREDENTIALS: [
                            ErrorDetailBuilder.create(
                                ErrorCategory.UNAUTHORIZED,
                                ErrorField.CREDENTIALS,
                                ErrorReason.INVALID_CREDENTIALS,
                                "Email or password is incorrect",
                            ),
                        ]
                    }
                )

            logger.exception(f"Cognito auth error for {email}: {e}")
            raise RuntimeError("Authentication failed")

    @staticmethod
    async def set_new_password(email: EmailStr, new_password: str, session: str):
        # Validate the password
        try:
            await validate_password(new_password, validation)
        except PasswordValidationError:
            raise ValidationException(
                details={
                    ErrorField.PASSWORD: [
                        ErrorDetailBuilder.create(
                            ErrorCategory.VALIDATION,
                            ErrorField.PASSWORD,
                            ErrorReason.INVALID,
                            "Password is invalid",
                        ),
                    ]
                }
            )

        # Switch temporary to permanent password
        try:
            response = await user_set_password_async(email, new_password, session)
            if response is None:
                raise PermissionError("Failed to set a new password")
            return response
        except ParamValidationError:
            raise PermissionError("Wrong session")
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code == UserErrorCode.USER_NOT_AUTHORIZED:
                raise UnauthorizedException(
                    details={
                        ErrorField.CREDENTIALS: [
                            ErrorDetailBuilder.create(
                                ErrorCategory.UNAUTHORIZED,
                                ErrorField.CREDENTIALS,
                                ErrorReason.INVALID_CREDENTIALS,
                                "Unauthorized",
                            ),
                        ]
                    }
                )
            elif code == UserErrorCode.USER_NOT_FOUND:
                raise NotFoundException(
                    details={
                        ErrorField.CREDENTIALS: [
                            ErrorDetailBuilder.create(
                                ErrorCategory.NOT_FOUND,
                                ErrorField.CREDENTIALS,
                                ErrorReason.NOT_FOUND,
                                "Email or password is incorrect",
                            ),
                        ]
                    }
                )
            logger.exception(f"Cognito error while setting password for {email}: {e}")
            raise RuntimeError("Failed to set password")
