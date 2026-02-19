import aioboto3  # type: ignore[import]
import hmac
import hashlib
import base64
from botocore.exceptions import ClientError
from aiobotocore.client import AioBaseClient  # type: ignore[import]
from typing import Optional

from app.auth.exceptions import CognitoError
from app.core.error_handling.error_model import ErrorDetail
from app.core.enums.errors import ErrorMessage
from app.core.exceptions.custom_exceptions import ValidationException


class CognitoService:
    def __init__(
        self,
        user_pool_id: str,
        client_id: str,
        client_secret: Optional[str] = None,
        region: str = "us-east-1",
    ):
        self.user_pool_id = user_pool_id
        self.client_id = client_id
        self.client_secret = client_secret
        self.region = region
        self._session = aioboto3.Session()

    async def _get_client(self) -> AioBaseClient:
        return self._session.client("cognito-idp", region_name=self.region)

    def generate_secret_hash(self, email: str) -> str | None:
        if not self.client_secret:
            return None
        digest = hmac.new(
            self.client_secret.encode(),
            f"{email}{self.client_id}".encode(),
            hashlib.sha256,
        ).digest()
        return base64.b64encode(digest).decode()

    async def send_reset_code(self, email: str) -> None:
        async with await self._get_client() as client:
            params = {"ClientId": self.client_id, "Username": email}
            secret_hash = self.generate_secret_hash(email)
            if secret_hash:
                params["SecretHash"] = secret_hash
            try:
                await client.forgot_password(**params)
            except ClientError as err:
                raise CognitoError(
                    "RESET_CODE_FAILED",
                    err.response.get("Error", {}).get("Message", "Cognito error"),
                )

    async def reset_password(self, email: str, code: str, new_password: str) -> None:
        """
        Confirm the forgot password request with Cognito.

        Raises ValidationException with proper ErrorDetail if code is invalid or expired.
        """
        async with await self._get_client() as client:
            params = {
                "ClientId": self.client_id,
                "Username": email,
                "ConfirmationCode": code,
                "Password": new_password,
            }

            secret_hash = self.generate_secret_hash(email)
            if secret_hash:
                params["SecretHash"] = secret_hash

            try:
                await client.confirm_forgot_password(**params)

            except ClientError as err:
                error_code = err.response.get("Error", {}).get("Code")
                error_messages = {
                    "CodeMismatchException": "The confirmation code you entered is incorrect.",
                    "ExpiredCodeException": "The confirmation code has expired. Please request a new one.",
                    "UserNotFoundException": "No user found with this email.",
                }

                field_mapping = {
                    "CodeMismatchException": "confirmation_code",
                    "ExpiredCodeException": "confirmation_code",
                    "UserNotFoundException": "email",
                }

                if error_code in error_messages:
                    field = field_mapping[error_code]
                    msg = error_messages[error_code]
                    raise ValidationException(
                        details={field: [ErrorDetail(key=field, message=msg)]},
                        message=ErrorMessage.VALIDATION_ERROR
                    )

                # Fallback for any other Cognito error
                raise ValidationException(
                    details={"confirmation_code": [ErrorDetail(
                        key="code",
                        message="Password reset failed. Please try again."
                    )]},
                    message=ErrorMessage.VALIDATION_ERROR
                )
