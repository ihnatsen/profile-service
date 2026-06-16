import httpx  # type: ignore[import]
from datetime import datetime

from app.core.exceptions.captcha_exceptions import CaptchaTimeoutError, CaptchaNetworkError
from app.captcha.schemas.response import CaptchaValidationResponse
from app.core.config import settings
from app.logger import logger


def _make_debug_response() -> CaptchaValidationResponse:
    from datetime import timezone
    return CaptchaValidationResponse(
        success=True,
        challenge_ts=datetime.now(timezone.utc),
        hostname=None,
        error_codes=[],
        score=1.0,
        action=None,
    )


def _build_captcha_payload(secret_key: str, response: str, remote_ip: str | None) -> dict:
    payload = {"secret": secret_key, "response": response}
    if remote_ip:
        payload["remoteip"] = remote_ip
    return payload


class CaptchaService:
    def __init__(
        self,
        secret_key: str,
        verify_url: str | None = None,
        timeout: float | None = None,
    ):
        self.secret_key = secret_key
        self.verify_url = verify_url or settings.captcha_verify_url
        self.timeout = timeout or settings.captcha_verify_timeout_seconds

    async def _call_captcha_api(self, payload: dict) -> CaptchaValidationResponse:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                http_resp = await client.post(self.verify_url, data=payload)
                http_resp.raise_for_status()
                data = http_resp.json()

            parsed = CaptchaValidationResponse(**data)

            if not parsed.success:
                from app.core.exceptions.captcha_exceptions import CaptchaInvalidError
                raise CaptchaInvalidError(error_codes=parsed.error_codes)

            return parsed

        except httpx.TimeoutException as e:
            logger.warning("CAPTCHA service timeout: %s", e)
            raise CaptchaTimeoutError("CAPTCHA verification timed out") from e

        except httpx.HTTPError as e:
            logger.exception("CAPTCHA service HTTP error")
            raise CaptchaNetworkError(f"Failed to reach CAPTCHA service: {e}") from e

    async def validate_captcha(
        self, response: str, remote_ip: str | None = None
    ) -> CaptchaValidationResponse:
        if getattr(settings, "debug", False):
            return _make_debug_response()

        payload = _build_captcha_payload(self.secret_key, response, remote_ip)
        return await self._call_captcha_api(payload)
