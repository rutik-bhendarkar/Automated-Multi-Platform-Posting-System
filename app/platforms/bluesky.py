"""Bluesky (AT Protocol) integration."""

import datetime as dt
import re
from typing import Any, Dict
from urllib.parse import quote, urlsplit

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
    def credentials(self) -> dict[str, str]:
        return {
            "BLUESKY_HANDLE": self._settings.bluesky_handle,
            "BLUESKY_APP_PASSWORD": self._settings.bluesky_app_password,
        }

    @staticmethod
    def _valid_handle(handle: str) -> bool:
        """Check the returned handle is a domain-style AT Protocol handle."""
        if len(handle) > 253:
            return False
        labels = handle.split(".")
        if len(labels) < 2:
            return False
        return all(
            1 <= len(label) <= 63
            and re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?", label)
            is not None
            for label in labels
        )

    async def _publish(self, message: str, client: httpx.AsyncClient) -> PostOutcome:
        service = self._settings.bluesky_service_url.rstrip("/")

        session_response = await client.post(
            f"{service}/xrpc/com.atproto.server.createSession",
            json={
                "identifier": self._settings.bluesky_handle,
                "password": self._settings.bluesky_app_password,
            },
        )
        self._check_bluesky_response(session_response)
        session = self._json(session_response)
        access_token = session.get("accessJwt")
        refresh_token = session.get("refreshJwt")
        handle = session.get("handle")
        did = session.get("did")
        if not all(
            isinstance(value, str) and value.strip()
            for value in (access_token, refresh_token, handle, did)
        ):
            raise PlatformError("Bluesky returned an incomplete session response.")
        if (
            re.fullmatch(r"did:[a-z0-9]+:[^\s/?#]+", did) is None
            or not self._valid_handle(handle)
        ):
            raise PlatformError("Bluesky returned an invalid session identity.")
        if session.get("active") is False:
            raise PlatformAuthError("Bluesky account is not active.")

        record_response = await client.post(
            f"{service}/xrpc/com.atproto.repo.createRecord",
            json={
                "repo": did,
                "collection": "app.bsky.feed.post",
                "record": self._build_record(message),
            },
            headers={"Authorization": f"Bearer {access_token}"},
        )
        self._check_bluesky_response(record_response)
        created = self._json(record_response)
        uri = created.get("uri")
        cid = created.get("cid")
        if not isinstance(uri, str) or not isinstance(cid, str) or not cid.strip():
            raise PlatformError("Bluesky returned an incomplete post confirmation.")
        parsed_uri = urlsplit(uri)
        path_parts = parsed_uri.path.strip("/").split("/")
        if (
            parsed_uri.scheme != "at"
            or parsed_uri.netloc != did
            or parsed_uri.query
            or parsed_uri.fragment
            or len(path_parts) != 2
            or parsed_uri.path != f"/{path_parts[0]}/{path_parts[1]}"
            or path_parts[0] != "app.bsky.feed.post"
            or re.fullmatch(r"[A-Za-z0-9._~:-]{1,512}", path_parts[1]) is None
        ):
            raise PlatformError("Bluesky returned an invalid post URI.")
        profile = quote(handle, safe=".-")
        rkey = quote(path_parts[1], safe=".-_~:")
        return PostOutcome(
            posted_url=f"https://bsky.app/profile/{profile}/post/{rkey}",
            public_access=True,
        )

    @staticmethod
    def _check_bluesky_response(response: httpx.Response) -> None:
        """Check status without echoing server details that could contain JWTs."""
        if response.is_success:
            return
        if response.status_code == 401:
            raise PlatformAuthError("Authentication failed (HTTP 401).")
        if response.status_code == 403:
            raise PlatformAuthError("Access forbidden (HTTP 403).")
        if response.status_code == 429:
            raise PlatformError("Rate limit exceeded (HTTP 429).")
        if response.status_code == 409:
            raise PlatformError("Conflict (HTTP 409).")
        if response.status_code == 422:
            raise PlatformError("Validation failed (HTTP 422).")
        raise PlatformError(f"API error (HTTP {response.status_code}).")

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
