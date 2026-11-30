"""Mastodon integration."""

import httpx

from app.platforms.base import BasePlatform, PlatformError, PostOutcome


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
    def credentials(self) -> dict[str, str]:
        return {
            "MASTODON_INSTANCE_URL": self._settings.mastodon_instance_url,
            "MASTODON_ACCESS_TOKEN": self._settings.mastodon_access_token,
        }

    def _api_url(self) -> str:
        configured_instance = self._settings.mastodon_instance_url
        if not isinstance(configured_instance, str) or not configured_instance.strip():
            raise PlatformError("Invalid MASTODON_INSTANCE_URL configuration.")
        instance = configured_instance.strip()
        if "://" not in instance:
            instance = f"https://{instance}"
        try:
            url = httpx.URL(instance)
        except (TypeError, ValueError, httpx.InvalidURL):
            raise PlatformError("Invalid MASTODON_INSTANCE_URL configuration.") from None
        if (
            url.scheme not in {"http", "https"}
            or not url.host
            or url.username
            or url.password
            or url.path not in {"", "/"}
            or url.query
            or url.fragment
        ):
            raise PlatformError("Invalid MASTODON_INSTANCE_URL configuration.")
        return str(url.copy_with(path="/api/v1/statuses"))

    def _visibility(self) -> str:
        """Return a supported configured visibility or fail before posting."""
        configured_value = self._settings.mastodon_visibility
        if not isinstance(configured_value, str):
            raise PlatformError("Invalid MASTODON_VISIBILITY configuration.")
        value = configured_value.strip().lower()
        allowed = {"public", "unlisted", "private", "direct"}
        if value not in allowed:
            raise PlatformError(
                "Invalid MASTODON_VISIBILITY configuration; expected public, "
                "unlisted, private or direct."
            )
        return value

    async def _publish(self, message: str, client: httpx.AsyncClient) -> PostOutcome:
        response = await client.post(
            self._api_url(),
            data={"status": message, "visibility": self._visibility()},
            headers={"Authorization": f"Bearer {self._settings.mastodon_access_token}"},
        )

        self._check_response(response)

        data = self._json(response)
        status_id = data.get("id")
        if not isinstance(status_id, str) or not status_id.strip():
            raise PlatformError("Unexpected response: Mastodon did not return a status ID.")
        visibility = data.get("visibility")
        if not isinstance(visibility, str) or visibility not in {
            "public", "unlisted", "private", "direct"
        }:
            raise PlatformError("Unexpected response: Mastodon returned an invalid visibility.")
        url = self._require_http_url(data.get("url"), "Mastodon status")
        return PostOutcome(posted_url=url, public_access=visibility == "public")
