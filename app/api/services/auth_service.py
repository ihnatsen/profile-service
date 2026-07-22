from datetime import datetime, timedelta, timezone

from botocore.exceptions import ClientError, ParamValidationError  # type: ignore
from fastapi import status
from pydantic import EmailStr

from app.api.user.schemas.user import LoginResponse
from app.api.user.validators import PasswordValidationError, validate_password
from app.core.constants import MAX_SIGN_IN_ATTEMPTS, SIGN_IN_BLOCK_SECONDS
from app.core.enums.errors import (
    ErrorCategory,
    ErrorCode,
    ErrorField,
    ErrorMessage,
    ErrorReason,
)
from app.core.error_handling.error_builder import ErrorDetailBuilder
from app.core.exceptions.base_exceptions import AppException
from app.core.exceptions.custom_exceptions import (
    NotFoundException,
    UnauthorizedException,
    ValidationException,
)
from app.core.utils.user_utils import generate_auth_password
from app.enums.user_enums import UserErrorCode
from app.infrastructure.aws.cognito_services import (
    admin_create_user_async,
    admin_delete_user_async,
    admin_set_temporary_password_async,
    cognito_sub_from_admin_create_response,
    global_sign_out_async,
    initiate_auth_async,
    user_set_password_async,
)
from app.infrastructure.aws.email_service import email_service
from app.logger import logger
from app.otp.helpers.get_redis import get_redis
from app.profile.schemas.user_lifecycle import CognitoUserCreated
from app.templates.email_template import temporary_password_template


class AuthService:
    """Service for user authentication and password management."""

    @staticmethod
    async def _generate_and_validate_password() -> str:
        try:
            password = await generate_auth_password()
            validate_password(password)
            return password
        except PasswordValidationError as e:
            logger.exception(f"Generated password does not meet policy: {e.errors}")
            raise RuntimeError("Generated temporary password is invalid")
        except Exception as e:
            logger.exception(f"Failed to generate password: {e}")
            raise RuntimeError("Failed to generate temporary password")

    @staticmethod
    async def _delete_orphan_user(email: EmailStr) -> None:
        try:
            await admin_delete_user_async(str(email))
        except ClientError as delete_exc:
            delete_code = delete_exc.response.get("Error", {}).get("Code", "")
            if delete_code != UserErrorCode.USER_NOT_FOUND:
                logger.exception(
                    "Failed to remove Cognito orphan for %s: %s", email, delete_exc
                )
                raise RuntimeError(
                    "Failed to remove orphaned Cognito user"
                ) from delete_exc

    @staticmethod
    async def _recreate_cognito_user(password: str, email: EmailStr) -> dict:
        try:
            return await admin_create_user_async(password, email)
        except ClientError as retry_exc:
            logger.exception(
                "Cognito recreate failed after orphan recovery: %s", retry_exc
            )
            raise RuntimeError(
                "Failed to create user in Cognito after orphan recovery"
            ) from retry_exc

    @staticmethod
    async def _recover_orphan_and_recreate(password: str, email: EmailStr) -> dict:
        await AuthService._delete_orphan_user(email)
        return await AuthService._recreate_cognito_user(password, email)

    @staticmethod
    async def _handle_create_user_client_error(
        e: ClientError, password: str, email: EmailStr, allow_orphan_recovery: bool
    ) -> dict:
        code = e.response["Error"]["Code"]
        if code != UserErrorCode.USERNAME_EXISTS:
            logger.exception(f"Cognito error: {e}")
            raise RuntimeError("Failed to create user in Cognito")

        if allow_orphan_recovery:
            return await AuthService._recover_orphan_and_recreate(password, email)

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

    @staticmethod
    async def _create_cognito_user(
        email: EmailStr, password: str, allow_orphan_recovery: bool
    ) -> dict:
        try:
            return await admin_create_user_async(password, email)
        except ClientError as e:
            return await AuthService._handle_create_user_client_error(
                e, password, email, allow_orphan_recovery
            )

    @staticmethod
    async def _extract_cognito_sub(response, email: EmailStr) -> str:
        cognito_sub = cognito_sub_from_admin_create_response(response)
        if not cognito_sub:
            logger.error("AdminCreateUser for %s did not return sub", email)
            try:
                await admin_delete_user_async(str(email))
            except Exception:
                logger.exception(
                    "Failed to roll back Cognito user after missing sub for %s", email
                )
            raise RuntimeError("Cognito did not return a user sub")
        return cognito_sub

    @staticmethod
    async def _get_message_id(response) -> str | None:
        try:
            return response.get("MessageId") if response else None
        except Exception:
            return None

    @staticmethod
    def _raise_unauthorized(field: ErrorField, message: str) -> None:
        raise UnauthorizedException(
            details={
                field: [
                    ErrorDetailBuilder.create(
                        ErrorCategory.UNAUTHORIZED,
                        field,
                        ErrorReason.INVALID_CREDENTIALS,
                        message,
                    )
                ]
            }
        )

    @staticmethod
    def _raise_not_found(field: ErrorField, message: str) -> None:
        raise NotFoundException(
            details={
                field: [
                    ErrorDetailBuilder.create(
                        ErrorCategory.NOT_FOUND,
                        field,
                        ErrorReason.NOT_FOUND,
                        message,
                    )
                ]
            }
        )

    @staticmethod
    def _handle_set_password_client_error(code: str, email: EmailStr) -> None:
        if code == UserErrorCode.USER_NOT_AUTHORIZED:
            AuthService._raise_unauthorized(ErrorField.CREDENTIALS, "Unauthorized")
        if code == UserErrorCode.USER_NOT_FOUND:
            AuthService._raise_not_found(
                ErrorField.CREDENTIALS, "Email or password is incorrect"
            )
        logger.exception(f"Cognito error while setting password for {email}: {code}")
        raise RuntimeError("Failed to set password")

    @staticmethod
    def _check_temporary_password(password: str) -> None:
        try:
            validate_password(password)
        except PasswordValidationError as e:
            logger.exception(f"Temporary password does not meet policy: {e.errors}")
            raise RuntimeError("Temporary password is invalid")

    @staticmethod
    async def _set_temporary_password_in_cognito(
        email: EmailStr, password: str
    ) -> None:
        try:
            await admin_set_temporary_password_async(password, email)
        except ClientError as e:
            if e.response["Error"]["Code"] == UserErrorCode.USER_NOT_FOUND:
                raise NotFoundException()
            logger.exception(f"Cognito error while updating temporary password: {e}")
            raise RuntimeError("Failed to update temporary password in Cognito")

    @staticmethod
    async def _set_password_in_cognito(email: EmailStr, password: str, session: str):
        try:
            response = await user_set_password_async(email, password, session)
            if response is None:
                raise PermissionError("Failed to set a new password")
            return response
        except ParamValidationError:
            raise PermissionError("Wrong session")
        except ClientError as e:
            AuthService._handle_set_password_client_error(
                e.response["Error"]["Code"], email
            )

    @staticmethod
    async def _get_redis_connection():
        """Get Redis connection with fallback for local development."""
        try:
            redis = get_redis()
            # Ping to check connection
            await redis.ping()
            return redis
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}. Rate limiting disabled.")
            return None

    @staticmethod
    async def _check_signin_rate_limit(email: EmailStr) -> None:
        redis = await AuthService._get_redis_connection()
        if redis is None:
            # Skip rate limiting if Redis is not available (local dev)
            return

        try:
            block_key = f"user:{email}:signin:blocked"
            is_blocked = await redis.exists(block_key)
            if is_blocked:
                ttl = await redis.ttl(block_key)
                minutes = (ttl + 59) // 60
                AuthService._raise_unauthorized(
                    ErrorField.CREDENTIALS,
                    f"Too many failed attempts. Try again after {minutes} minutes.",
                )
        except UnauthorizedException:
            # Re-raise UnauthorizedException - don't swallow it
            raise
        except Exception as e:
            logger.warning(f"Redis error in rate limiting: {e}. Skipping check.")
            return

    @staticmethod
    async def _handle_failed_signin(email: EmailStr) -> None:
        redis = await AuthService._get_redis_connection()
        if redis is None:
            # Skip if Redis not available
            AuthService._raise_unauthorized(
                ErrorField.CREDENTIALS, "Incorrect email or password"
            )
            return

        try:
            block_key = f"user:{email}:signin:blocked"
            attempts_key = f"user:{email}:signin:attempts"

            attempts = await redis.incr(attempts_key)
            await redis.expire(attempts_key, SIGN_IN_BLOCK_SECONDS)

            if attempts >= MAX_SIGN_IN_ATTEMPTS:
                await redis.set(block_key, 1, ex=SIGN_IN_BLOCK_SECONDS)
                await redis.delete(attempts_key)
                raise AppException(
                    code=ErrorCode.RATE_LIMIT_EXCEEDED,
                    message=ErrorMessage.TOO_MANY_REQUESTS,
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                )

            AuthService._raise_unauthorized(
                ErrorField.CREDENTIALS, "Incorrect email or password"
            )
        except AppException:
            raise
        except UnauthorizedException:
            raise
        except Exception as e:
            logger.warning(
                f"Redis error handling failed signin: {e}. Falling back to default."
            )
            AuthService._raise_unauthorized(
                ErrorField.CREDENTIALS, "Incorrect email or password"
            )

    @staticmethod
    async def create_user_with_temporary_password(
        email: EmailStr,
        *,
        allow_orphan_recovery: bool = False,
    ) -> CognitoUserCreated:
        """Create Cognito user with temporary password."""
        password = await AuthService._generate_and_validate_password()
        response = await AuthService._create_cognito_user(
            email, password, allow_orphan_recovery
        )
        cognito_sub = await AuthService._extract_cognito_sub(response, email)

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
        AuthService._check_temporary_password(password)
        await AuthService._set_temporary_password_in_cognito(email, password)

    @staticmethod
    async def send_temporary_password_email(email: EmailStr, password: str):
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=24)).strftime(
            "%Y-%m-%d %H:%M UTC"
        )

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
            message_id = await AuthService._get_message_id(response)
            logger.info("SES send email: to=%s message_id=%s", email, message_id)

        except ClientError as e:
            error_msg = e.response.get("Error", {}).get("Message", str(e))
            logger.exception(f"SES email sending failure for {email}: {error_msg}")
            raise RuntimeError(f"Failed to send email: {error_msg}")

        except Exception as e:
            logger.exception(f"Unexpected error while sending email: {e}")
            raise RuntimeError("Failed to send email")

    @staticmethod
    async def authenticate_user(email: EmailStr, password: str) -> LoginResponse:
        await AuthService._check_signin_rate_limit(email)

        try:
            result = await initiate_auth_async(email, password)
            redis = await AuthService._get_redis_connection()
            if redis is not None:
                await redis.delete(f"user:{email}:signin:attempts")
            return LoginResponse.model_validate(result)
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code in (
                UserErrorCode.USER_NOT_AUTHORIZED,
                UserErrorCode.USER_NOT_FOUND,
            ):
                await AuthService._handle_failed_signin(email)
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

        return await AuthService._set_password_in_cognito(email, password, session)
