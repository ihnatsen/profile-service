import boto3  # type: ignore
import asyncio
from app.logger import logger
from botocore.exceptions import ClientError  # type: ignore
from app.core.config import settings
import time


class EmailService:
    def __init__(self):
        self.client = boto3.client("ses", region_name=settings.aws.region)

    def send_email(
        self, to: str, subject: str, text: str, html: str | None = None
    ) -> dict[str, str]:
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
                Source=settings.default_email_from,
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

    async def async_send_email(
        self, to: str, subject: str, text: str, html: str | None = None
    ) -> dict[str, str]:
        # Dev / test fallback: when running in debug mode, avoid calling SES
        # (useful for local development or CI when SES is not configured).
        try:
            if getattr(settings, "debug", False):
                fake_id = f"dev-{int(time.time())}"
                logger.info(
                    "EmailService in debug mode: skipping SES send "
                    "(to=%s) message_id=%s",
                    to,
                    fake_id,
                )
                return {"MessageId": fake_id}
        except Exception:
            # If settings check fails for any reason, fall back to real send
            logger.exception(
                "Failed to check settings.debug for email fallback"
            )

        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            None,  # use default executor
            email_service.send_email,  # function to execute
            to,  # *args passed to send_email()
            subject,
            text,
            html,
        )


email_service = EmailService()
