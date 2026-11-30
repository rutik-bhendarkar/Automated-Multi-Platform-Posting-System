"""DEV Community (Forem API v1) integration."""

import httpx

from app.platforms.base import BasePlatform, PlatformAuthError, PlatformError, PostOutcome
from app.utils.text import build_title


class DevToPlatform(BasePlatform):
    """Publishes the message as a short public article on DEV (dev.to).

    Docs: https://developers.forem.com/api/v1  (POST /api/articles)
    Auth: ``api-key`` header with a key from https://dev.to/settings/extensions
    Rate limit: Forem applies standard rate limits; 429 responses are reported
    as rate-limit errors without retrying (to avoid duplicate posts).
    """

    name = "DEV Community"
    API_URL = "https://dev.to/api/articles"

    @property
    def credentials(self) -> dict[str, str]:
        return {"DEVTO_API_KEY": self._settings.devto_api_key}

    async def _publish(self, message: str, client: httpx.AsyncClient) -> PostOutcome:
        payload = {
            "article": {
                "title": build_title(message),
                "body_markdown": message,
                "published": True,
            }
        }
        headers = {
            "api-key": self._settings.devto_api_key,
            "Accept": "application/vnd.forem.api-v1+json",
            "Content-Type": "application/json",
        }
        response = await client.post(self.API_URL, json=payload, headers=headers)

        # Map specific HTTP errors before the generic handler.
        if response.status_code == 401:
            raise PlatformAuthError("Authentication failed (HTTP 401): invalid or missing DEVTO_API_KEY.")
        if response.status_code == 403:
            raise PlatformAuthError("Access forbidden (HTTP 403): DEV Community rejected the request.")
        if response.status_code == 429:
            raise PlatformError("Rate limit exceeded (HTTP 429): DEV Community rate limit reached.")

        if response.status_code != 201:
            self._check_response(response)
            raise PlatformError(
                f"Unexpected response: DEV Community returned HTTP "
                f"{response.status_code} instead of 201."
            )

        data = self._json(response)
        if data.get("published") is not True:
            raise PlatformError(
                "Unexpected response: DEV Community did not confirm article publication."
            )
        url = self._require_http_url(data.get("url"), "DEV article")
        return PostOutcome(posted_url=url, public_access=True)
