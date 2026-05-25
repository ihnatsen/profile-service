from datetime import datetime, timezone, timedelta
from pydantic import EmailStr
from botocore.exceptions import ClientError, ParamValidationError  # type: ignore

from app.logger import logger
from app.enums.user_enums import UserErrorCode
from app.infrastructure.aws.cognito_services import (
    admin_create_user_async,
    admin_set_temporary_password_async,
    user_set_password_async,
    initiate_auth_async,
    global_sign_out_async,
    admin_delete_user_async,
    cognito_sub_from_admin_create_response,
)
from app.infrastructure.aws.email_service import email_service
from app.templates.email_template import temporary_password_template
from app.core.utils.user_utils import generate_auth_password
from app.api.user.validators import validate_password, PasswordValidationError
from app.core.exceptions.custom_exceptions import (
    UnauthorizedException,
    NotFoundException,
    ValidationException,
)
from app.core.error_handling.error_builder import ErrorDetailBuilder
from app.core.enums.errors import ErrorField, ErrorReason, ErrorCategory
from app.profile.schemas.user_lifecycle import CognitoUserCreated


class AuthService:
    """
    Service for user authentication and password management.
    """

    @staticmethod
    async def create_user_with_temporary_password(
        email: EmailStr,
        *,
        allow_orphan_recovery: bool = False,
    ) -> CognitoUserCreated:
        """Create Cognito user.

        When ``allow_orphan_recovery`` is True (sign-up only), a Cognito user
        with no matching DB row is removed and creation is retried once.
        Caller must have already verified no RDS row exists for this email.
        """
        try:
            password = await generate_auth_password()
            validate_password(password)
        except PasswordValidationError as e:
            logger.exception(f"Generated password does not meet policy: {e.errors}")
            raise RuntimeError("Generated temporary password is invalid")
        except Exception as e:
            logger.exception(f"Failed to generate password: {e}")
            raise RuntimeError("Failed to generate temporary password")

        try:
            response = await admin_create_user_async(password, email)
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code == UserErrorCode.USERNAME_EXISTS:
                if allow_orphan_recovery:
                    try:
                        await admin_delete_user_async(str(email))
                    except ClientError as delete_exc:
                        delete_code = delete_exc.response.get("Error", {}).get(
                            "Code", ""
                        )
                        if delete_code != UserErrorCode.USER_NOT_FOUND:
                            logger.exception(
                                "Failed to remove Cognito orphan for %s: %s",
                                email,
                                delete_exc,
                            )
                            raise RuntimeError(
                                "Failed to remove orphaned Cognito user"
                            ) from delete_exc
                    try:
                        response = await admin_create_user_async(password, email)
                    except ClientError as retry_exc:
                        logger.exception(
                            "Cognito recreate failed after orphan recovery: %s",
                            retry_exc,
                        )
                        raise RuntimeError(
                            "Failed to create user in Cognito after orphan recovery"
                        ) from retry_exc
                else:
                    logger.warning(f"User already exists: {email}")
                    raise ValidationException(
                        details={
                            ErrorField.EMAIL: [
                                ErrorDetailBuilder.create(
                                    ErrorCategory.VALIDATION,
                                    ErrorField.EMAIL,
                                    ErrorReason.ALREADY_EXISTS,
                                    "User already exists",
                                )
                            ]
                        }
                    )
            else:
                logger.exception(f"Cognito error: {e}")
                raise RuntimeError("Failed to create user in Cognito")

        cognito_sub = cognito_sub_from_admin_create_response(response)
        if not cognito_sub:
            logger.error("AdminCreateUser for %s did not return sub", email)
            try:
                await admin_delete_user_async(str(email))
            except Exception:
                logger.exception(
                    "Failed to roll back Cognito user after missing sub for %s",
                    email,
                )
            raise RuntimeError("Cognito did not return a user sub")

        logger.info(f"User {email} created with temporary password")
        return CognitoUserCreated(
            temporary_password=password,
            cognito_sub=cognito_sub,
        )

    @staticmethod
    async def admin_delete_user(
        identifier: str, cognito_sub: str | None = None
    ) -> bool:
        """Delete user from Cognito (email and optional sub)."""
        return await admin_delete_user_async(identifier, cognito_sub)

    @staticmethod
    async def set_temporary_password(email: EmailStr, password: str) -> None:
        try:
            validate_password(password)
        except PasswordValidationError as e:
            logger.exception(f"Temporary password does not meet policy: {e.errors}")
            raise RuntimeError("Temporary password is invalid")

        try:
            await admin_set_temporary_password_async(password, email)
        except ClientError as e:
            if e.response["Error"]["Code"] == UserErrorCode.USER_NOT_FOUND:
                raise NotFoundException()

            logger.exception(f"Cognito error while updating temporary password: {e}")
            raise RuntimeError("Failed to update temporary password in Cognito")

    @staticmethod
    async def send_temporary_password_email(email: EmailStr, password: str):
        expires_at = (
            datetime.now(timezone.utc) + timedelta(hours=24)
        ).strftime("%Y-%m-%d %H:%M UTC")

        try:
            subject, text, html = await temporary_password_template(
                expires_at, password
            )

            response = await email_service.async_send_email(
                to=email,
                subject=subject,
                text=text,
                html=html,
            )

            try:
                message_id = response.get("MessageId") if response else None
            except Exception:
                message_id = None

            logger.info(
                "SES send email: to=%s message_id=%s",
                email,
                message_id,
            )

        except ClientError as e:
            error_msg = e.response.get("Error", {}).get("Message", str(e))
            logger.exception(f"SES email sending failure for {email}: {error_msg}")
            raise RuntimeError(f"Failed to send email: {error_msg}")

        except Exception as e:
            logger.exception(f"Unexpected error while sending email: {e}")
            raise RuntimeError("Failed to send email")

    @staticmethod
    async def authenticate_user(email: EmailStr, password: str):
        try:
            return await initiate_auth_async(email, password)

        except ClientError as e:
            code = e.response["Error"]["Code"]

            if code in (
                UserErrorCode.USER_NOT_AUTHORIZED,
                UserErrorCode.USER_NOT_FOUND,
            ):
                raise UnauthorizedException(
                    details={
                        ErrorField.CREDENTIALS: [
                            ErrorDetailBuilder.create(
                                ErrorCategory.UNAUTHORIZED,
                                ErrorField.CREDENTIALS,
                                ErrorReason.INVALID_CREDENTIALS,
                                "Email or password is incorrect",
                            )
                        ]
                    }
                )

            logger.exception(f"Cognito auth error for {email}: {e}")
            raise RuntimeError("Authentication failed")

    @staticmethod
    async def sign_out(access_token: str):
        try:
            await global_sign_out_async(access_token)
        except ClientError as e:
            logger.exception(f"Cognito sign out error: {e}")
            raise RuntimeError("Failed to sign out")

    @staticmethod
    async def set_new_password(email: EmailStr, password: str, session: str):
        try:
            validate_password(password)

        except PasswordValidationError as e:
            raise ValidationException(
                details={
                    ErrorField.PASSWORD: [
                        ErrorDetailBuilder.create(
                            ErrorCategory.VALIDATION,
                            ErrorField.PASSWORD,
                            ErrorReason.INVALID,
                            error,
                        )
                        for error in e.errors
                    ]
                }
            )

        try:
            response = await user_set_password_async(email, password, session)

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
                            )
                        ]
                    }
                )

            if code == UserErrorCode.USER_NOT_FOUND:
                raise NotFoundException(
                    details={
                        ErrorField.CREDENTIALS: [
                            ErrorDetailBuilder.create(
                                ErrorCategory.NOT_FOUND,
                                ErrorField.CREDENTIALS,
                                ErrorReason.NOT_FOUND,
                                "Email or password is incorrect",
                            )
                        ]
                    }
                )

            logger.exception(
                f"Cognito error while setting password for {email}: {e}"
            )
            raise RuntimeError("Failed to set password")
