import boto3 # type: ignore
import asyncio
import logging
from typing import Any
from app.infrastructure.AWS.cognito_client import get_cognito_client
from botocore.exceptions import ClientError # type: ignore


from app.core.config import settings

logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self):
        self.client = boto3.client("ses", region_name=settings.AWS_REGION)

    def send_email(
        self, to: str, subject: str, text: str, html: str | None = None
    ) -> dict[str, Any]:
        """Blocking SES send (will be executed in thread pool)."""
        try:
            body = {
                "Text": {
                    "Charset": "UTF-8",
                    "Data": text,
                }
            }

            if html:
                body["Html"] = {
                    "Charset": "UTF-8",
                    "Data": html,
                }

            response = self.client.send_email(
                Source=settings.DEFAULT_EMAIL_FROM,
                Destination={"ToAddresses": [to]},
                Message={
                    "Subject": {"Charset": "UTF-8", "Data": subject},
                    "Body": body,
                },
            )

        except ClientError as e:
            msg = f"SES email failure: {e.response['Error']['Message']}"
            logger.exception(msg)
            raise

        except Exception as e:
            msg = f"Unexpected SES error: {e!s}"
            logger.exception(msg)
            raise

        else:
            return response


email_service = EmailService()


async def async_send_email(
    to: str, subject: str, text: str, html: str | None = None
) -> dict[str, Any]:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        None,  # use default executor
        email_service.send_email,  # function to execute
        to,  # *args passed to send_email()
        subject,
        text,
        html,
    )
