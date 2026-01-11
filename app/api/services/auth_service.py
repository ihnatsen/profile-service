import logging
from datetime import datetime, timezone, timedelta
from botocore.exceptions import ClientError, ParamValidationError # type: ignore
from app.infrastructure.AWS.cognito_services import (
    admin_create_user_async,
    user_set_password_async,
    initiate_auth_async,
)
from app.infrastructure.AWS.email_service import async_send_email
from app.templates.email_template import temporary_password_template
from app.utils.user_utils import generate_password
from app.api.user.validators import (
    validate_password,
    validation,
    PasswordValidationError,
)

logger = logging.getLogger(__name__)


class AuthService:
    @staticmethod
    async def create_user_with_temporary_password(email: str) -> str:
        """Creating user and returns a temporary password"""
        # Generate temporary password
        try:
            password = generate_password()
        except Exception as e:
            logger.exception(f"Failed to generate password: {e}")
            raise RuntimeError("Failed to generate temporary password")

        # Creating the user in AWS Cognito
        try:
            await admin_create_user_async(password, email)
        except ClientError as e:
            if e.response["Error"]["Code"] == "UsernameExistsException":
                logger.warning(f"User already exists: {email}")
                raise ValueError("User already exists")
            logger.exception(f"Cognito error: {e}")
            raise RuntimeError("Failed to create user in Cognito")

        logger.info(f"User {email} created with temporary password")
        return password

    @staticmethod
    # Creating the letter
    async def send_temporary_password_email(email: str, password: str):
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=24)).strftime(
            "%Y-%m-%d %H:%M UTC"
        )
        # Sending the letter
        try:
            subject, text, html = temporary_password_template(expires_at, password)
            await async_send_email(to=email, subject=subject, text=text, html=html)
        except ClientError as e:
            error_msg = e.response.get("Error", {}).get("Message", str(e))
            logger.exception(f"SES email sending failure for {email}: {error_msg}")
            raise RuntimeError(f"Failed to send email: {error_msg}")
        except Exception as e:
            logger.exception(f"Unexpected error while sending email: {e}")
            raise RuntimeError("Failed to send email")

    @staticmethod
    async def authenticate_user(email: str, temporary_password: str):
        try:
            return await initiate_auth_async(email, temporary_password)
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code == "NotAuthorizedException":
                raise PermissionError("Email or password is incorrect")
            elif code == "UserNotFoundException":
                raise LookupError("User not found")
            logger.exception(f"Cognito auth error for {email}: {e}")
            raise RuntimeError("Authentication failed")

    @staticmethod
    async def set_new_password(email: str, new_password: str, session: str):
        # Validate the password
        try:
            validate_password(new_password, validation)
        except PasswordValidationError as e:
            raise ValueError({"message": "Password is invalid", "errors": e.errors})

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
            if code == "NotAuthorizedException":
                raise PermissionError("Email or password is incorrect")
            elif code == "UserNotFoundException":
                raise LookupError("User not found")
            logger.exception(f"Cognito error while setting password for {email}: {e}")
            raise RuntimeError("Failed to set password")
