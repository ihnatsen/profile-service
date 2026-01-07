import logging
from enum import Enum
from botocore.exceptions import ParamValidationError  # type: ignore
from datetime import datetime, timezone, timedelta
from app.infrastructure.AWS.email_service import async_send_email
from fastapi import HTTPException, Depends, Response
from starlette import status
from app.db.deps import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from botocore.errorfactory import ClientError  # type: ignore
from app.templates.email_template import temporary_password_template
from app.infrastructure.AWS.cognito_client import get_cognito_client
from app.utils.user_utils import generate_password
from app.infrastructure.AWS.cognito_services import (
    admin_create_user_async,
    user_set_password_async,
    initiate_auth_async,
)

from app.api.user.validators import (
    validate_password,
    validation,
    PasswordValidationError,
)

from app.api.user.schemas import (
    SendTemporaryPasswordRequest,
    SendTemporaryPasswordResponse,
    InitiateAuthRequest,
    InitiateAuthResponse,
    SetPasswordRequest,
    SetPasswordResponse,
    AuthResult,
)


logger = logging.getLogger(__name__)

client = get_cognito_client()


class AccountStatuses(Enum):
    NEW_PASSWORD_REQUIRED = "NEW_PASSWORD_REQUIRED"


async def send_temporary_password_view(
    request: SendTemporaryPasswordRequest, db: AsyncSession = Depends(get_db)
) -> SendTemporaryPasswordResponse:

    # Generate expiration date
    expires_at = (datetime.now(timezone.utc) + timedelta(hours=24)).strftime(
        "%Y-%m-%d %H:%M UTC"
    )

    # Generate temporary password
    try:
        password = generate_password()
    except Exception as e:
        logger.exception(f"Failed to generate password: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate temporary password.",
        )

    # Creating the user in AWS Cognito
    try:
        await admin_create_user_async(password, request.email)
    except client.exceptions.UsernameExistsException:
        logger.exception(f"User already exists: {request.email}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The user with this email already exists.",
        )
    except client.exceptions.ClientError as e:
        logger.exception(f"Cognito error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user.",
        )

    logger.info(f"User {request.email} created with temporary password")

    # Creating the letter
    try:
        subject, text, html = temporary_password_template(expires_at, password)
    except Exception as e:
        logger.exception(f"Failed to create email template: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create email content.",
        )

    # Sending the letter
    try:
        await async_send_email(to=request.email, subject=subject, text=text, html=html)
    except ClientError as e:
        error_msg = e.response.get("Error", {}).get("Message", str(e))
        logger.exception(f"SES email sending failure for {request.email}: {error_msg}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send email: {error_msg}",
        )
    except Exception as e:
        logger.exception(f"Unexpected error while sending email: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send email due to an unexpected error.",
        )

    logger.info(f"Email sent to user {request.email}")
    return SendTemporaryPasswordResponse(
        message="Temporary password has been sent to your email."
    )


async def user_log_in_view(
    request: InitiateAuthRequest, response: Response
) -> InitiateAuthResponse | AuthResult:
    try:
        auth_response = await initiate_auth_async(
            request.email, request.temporary_password
        )

        if auth_response is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Login failed"
            )

        if isinstance(auth_response, InitiateAuthResponse):
            response.status_code = status.HTTP_200_OK
            return auth_response

        elif isinstance(auth_response, AuthResult):
            response.status_code = status.HTTP_200_OK
            return auth_response

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected response from auth service",
        )

    except client.exceptions.NotAuthorizedException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect",
        )

    except client.exceptions.UserNotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    except Exception as e:
        logger.exception(f"Unexpected error for {request.email}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


async def set_password_view(request: SetPasswordRequest) -> SetPasswordResponse:
    logger.info(f"set_password called for email: {request.email}")

    # Validate the password
    try:
        validate_password(request.new_password, validation)
    except PasswordValidationError as e:
        logger.warning(f"Password is invalid for {request.email}: {e.errors}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Password is invalid", "errors": e.errors},
        )

    # Switch temporary to permanent password
    try:
        response = await user_set_password_async(
            request.email, request.new_password, request.session
        )
        if response is None:
            logger.warning(f"Failed to set new password for {request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Failed to set a new password",
            )

        logger.info(f"Password successfully set for {request.email}")
        return response

    except ParamValidationError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Wrong session"
        )

    except client.exceptions.NotAuthorizedException:
        logger.warning(f"NotAuthorizedException for {request.email}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect",
        )

    except client.exceptions.UserNotFoundException:
        logger.warning(f"UserNotFoundException for {request.email}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    except Exception as e:
        logger.exception(f"Unhandled error for {request.email}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )
