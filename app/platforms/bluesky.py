"""Bluesky (AT Protocol) integration."""

import datetime as dt
from typing import Any, Dict

import httpx

from app.platforms.base import BasePlatform, PlatformAuthError, PlatformError, PostOutcome
from app.utils.text import find_message_url, utf8_byte_range


class BlueskyPlatform(BasePlatform):
    """Publishes the message as a public Bluesky post.

    Docs: https://docs.bsky.app/docs/get-started
    Flow: com.atproto.server.createSession (handle + app password), then
          com.atproto.repo.createRecord with collection ``app.bsky.feed.post``.
    Auth: App password exchanged for an access JWT (expires after a few minutes)
          and a refresh JWT. The access JWT is used as a Bearer token.
    Rate limit: PDS rate limits apply; 429 responses are reported without retrying.
    """

    name = "Bluesky"

    @property
    def credentials(self):
        return {
            "BLUESKY_HANDLE": self._settings.bluesky_handle,
            "BLUESKY_APP_PASSWORD": self._settings.bluesky_app_password,
        }

    async def _publish(self, message: str, client: httpx.AsyncClient) -> PostOutcome:
        service = self._settings.bluesky_service_url.rstrip("/")

        # Step 1: authenticate with the app password.
        session_response = await client.post(
            f"{service}/xrpc/com.atproto.server.createSession",
            json={
                "identifier": self._settings.bluesky_handle,
                "password": self._settings.bluesky_app_password,
            },
        )

        if session_response.status_code == 401:
            detail = self._extract_detail(session_response)
            raise PlatformAuthError(f"Authentication failed (HTTP 401){': ' + detail if detail else ''}.")
        if session_response.status_code == 403:
            raise PlatformAuthError("Access forbidden (HTTP 403): Bluesky rejected the session.")
        if session_response.status_code == 429:
            raise PlatformError("Rate limit exceeded (HTTP 429): Bluesky rate limit reached.")

        self._check_response(session_response)
        session = self._json(session_response)
        access_token, did = session.get("accessJwt"), session.get("did")
        if not access_token or not did:
            raise PlatformError("Bluesky returned an incomplete session response.")

        # Step 2: create the post record.
        record_response = await client.post(
            f"{service}/xrpc/com.atproto.repo.createRecord",
            json={
                "repo": did,
                "collection": "app.bsky.feed.post",
                "record": self._build_record(message),
            },
            headers={"Authorization": f"Bearer {access_token}"},
        )

        if record_response.status_code == 401:
            detail = self._extract_detail(record_response)
            raise PlatformAuthError(f"Authentication failed (HTTP 401){': ' + detail if detail else ''}.")
        if record_response.status_code == 403:
            raise PlatformAuthError("Access forbidden (HTTP 403): Bluesky rejected the post.")
        if record_response.status_code == 429:
            raise PlatformError("Rate limit exceeded (HTTP 429): Bluesky rate limit reached.")

        self._check_response(record_response)
        created = self._json(record_response)

        uri = created.get("uri")
        if not uri:
            raise PlatformError("Bluesky did not return the post URI.")
        rkey = uri.rsplit("/", 1)[-1]
        profile = session.get("handle") or did
        return PostOutcome(
            posted_url=f"https://bsky.app/profile/{profile}/post/{rkey}",
            public_access=True,
        )

    @staticmethod
    def _build_record(message: str) -> Dict[str, Any]:
        """Build the post record, turning the URL into a clickable link facet."""
        created_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        record: Dict[str, Any] = {
            "$type": "app.bsky.feed.post",
            "text": message,
            "createdAt": created_at,
        }
        found = find_message_url(message)
        if found:
            url, start, end = found
            byte_start, byte_end = utf8_byte_range(message, start, end)
            record["facets"] = [
                {
                    "index": {"byteStart": byte_start, "byteEnd": byte_end},
                    "features": [{"$type": "app.bsky.richtext.facet#link", "uri": url}],
                }
            ]
        return record
