"""Mastodon integration."""

import httpx

from app.platforms.base import BasePlatform, PlatformAuthError, PlatformError, PostOutcome


class MastodonPlatform(BasePlatform):
    """Publishes the message as a status on a Mastodon instance.

    Docs: https://docs.joinmastodon.org/methods/statuses/  (POST /api/v1/statuses)
    Auth: OAuth 2.0 bearer access token with the ``write:statuses`` scope.
    Visibility: configurable via ``MASTODON_VISIBILITY`` (default: ``public``);
      supported values: ``public``, ``unlisted``, ``private``, ``direct``.
    Rate limit: 429 responses are reported without retrying to avoid duplicate posts.
    """

    name = "Mastodon"

    @property
    def credentials(self):
        return {
            "MASTODON_INSTANCE_URL": self._settings.mastodon_instance_url,
            "MASTODON_ACCESS_TOKEN": self._settings.mastodon_access_token,
        }

    def _api_url(self) -> str:
        instance = self._settings.mastodon_instance_url.rstrip("/")
        if not instance.lower().startswith(("http://", "https://")):
            instance = f"https://{instance}"
        return f"{instance}/api/v1/statuses"

    def _visibility(self) -> str:
        """Return the configured visibility, defaulting to ``public``."""
        value = (self._settings.mastodon_visibility or "public").strip().lower()
        allowed = {"public", "unlisted", "private", "direct"}
        return value if value in allowed else "public"

    async def _publish(self, message: str, client: httpx.AsyncClient) -> PostOutcome:
        response = await client.post(
            self._api_url(),
            json={"status": message, "visibility": self._visibility()},
            headers={"Authorization": f"Bearer {self._settings.mastodon_access_token}"},
        )

        # Map specific HTTP errors before the generic handler.
        if response.status_code == 401:
            raise PlatformAuthError("Authentication failed (HTTP 401): invalid Mastodon access token.")
        if response.status_code == 403:
            raise PlatformAuthError("Access forbidden (HTTP 403): Mastodon rejected the request.")
        if response.status_code == 429:
            raise PlatformError("Rate limit exceeded (HTTP 429): Mastodon rate limit reached.")

        self._check_response(response)

        data = self._json(response)
        url = data.get("url") or data.get("uri")
        if not url:
            raise PlatformError("Unexpected response: Mastodon did not return the post URL.")
        return PostOutcome(posted_url=url, public_access=data.get("visibility") == "public")
