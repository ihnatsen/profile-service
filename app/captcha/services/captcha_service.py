import logging

import httpx

from app.captcha.exceptions import CaptchaTimeoutError, CaptchaNetworkError
from app.captcha.schemas.response import CaptchaValidationResponse

logger = logging.getLogger(__name__)


class CaptchaService:
    def __init__(
        self,
        secret_key: str,
        verify_url: str = "https://www.google.com/recaptcha/api/siteverify",
        timeout: float = 5.0,
    ):
        self.secret_key = secret_key
        self.verify_url = verify_url
        self.timeout = timeout

    async def validate_captcha(
        self, response: str, remote_ip: str | None = None
    ) -> CaptchaValidationResponse:
        payload = {"secret": self.secret_key, "response": response}
        if remote_ip:
            payload["remoteip"] = remote_ip

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(self.verify_url, data=payload)
                resp.raise_for_status()
                data = resp.json()

            return CaptchaValidationResponse(**data)

        except httpx.TimeoutException as e:
            logger.warning("CAPTCHA service timeout: %s", e)
            raise CaptchaTimeoutError("CAPTCHA verification timed out") from e

        except httpx.HTTPError as e:
            logger.exception("CAPTCHA service HTTP error")
            raise CaptchaNetworkError(f"Failed to reach CAPTCHA service: {e}") from e