from typing import Any

import boto3  # type: ignore[import]
from botocore.exceptions import ClientError  # type: ignore[import]

from app.core.config import settings
from app.logger import logger


class EmailService:
    def __init__(self):
        self.client = boto3.client("ses", region_name=settings.aws.region)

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


email_service = EmailService()
