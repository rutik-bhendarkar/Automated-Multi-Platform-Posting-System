"""LinkedIn (Posts API) integration."""

import re
from urllib.parse import quote

import httpx

from app.platforms.base import BasePlatform, PlatformAuthError, PlatformError, PostOutcome
from app.utils.text import escape_little_text

_AUTHOR_URN = re.compile(r"^urn:li:(person|organization):[A-Za-z0-9._-]+$")
_API_VERSION = re.compile(r"^20\d{2}(0[1-9]|1[0-2])$")
_POST_URN = re.compile(r"^urn:li:(?:share|ugcPost):[A-Za-z0-9._-]+$")
_OLDEST_ACTIVE_API_VERSION = "202601"
_LATEST_API_VERSION = "202611"


class LinkedInPlatform(BasePlatform):
    """Publishes the message as a public post on a LinkedIn member profile.

    Docs: https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api
    Auth: OAuth 2.0 member access token with the ``w_member_social`` permission
          ("Share on LinkedIn" product). The author is a ``urn:li:person:...`` URN.
    """

    name = "LinkedIn"
    API_URL = "https://api.linkedin.com/rest/posts"

    @property
    def credentials(self) -> dict[str, str]:
        return {
            "LINKEDIN_ACCESS_TOKEN": self._settings.linkedin_access_token,
            "LINKEDIN_AUTHOR_URN": self._settings.linkedin_author_urn,
        }

    def _author_type(self) -> str:
        """Validate the configured author URN and identify its required scope."""
        urn = self._settings.linkedin_author_urn
        if not isinstance(urn, str):
            raise PlatformError(
                "Invalid LINKEDIN_AUTHOR_URN; expected a person or organization URN."
            )
        match = _AUTHOR_URN.fullmatch(urn)
        if match is None:
            raise PlatformError(
                "Invalid LINKEDIN_AUTHOR_URN; expected a person or organization URN."
            )
        return match.group(1)

    async def _publish(self, message: str, client: httpx.AsyncClient) -> PostOutcome:
        author_type = self._author_type()
        version = self._settings.linkedin_api_version
        if (
            not isinstance(version, str)
            or _API_VERSION.fullmatch(version) is None
            or not _OLDEST_ACTIVE_API_VERSION <= version <= _LATEST_API_VERSION
        ):
            raise PlatformError(
                "Unsupported LINKEDIN_API_VERSION; use an active version from "
                "202601 through 202611."
            )

        headers = {
            "Authorization": f"Bearer {self._settings.linkedin_access_token}",
            "Linkedin-Version": version,
            "X-Restli-Protocol-Version": "2.0.0",
            "Content-Type": "application/json",
        }
        payload = {
            "author": self._settings.linkedin_author_urn,
            # LinkedIn parses "little text"; reserved characters must be escaped.
            "commentary": escape_little_text(message),
            "visibility": "PUBLIC",
            "distribution": {
                "feedDistribution": "MAIN_FEED",
                "targetEntities": [],
                "thirdPartyDistributionChannels": [],
            },
            "lifecycleState": "PUBLISHED",
            "isReshareDisabledByAuthor": False,
        }
        response = await client.post(self.API_URL, json=payload, headers=headers)

        if response.status_code == 401:
            raise PlatformAuthError(
                "Authentication failed (HTTP 401): invalid or expired LinkedIn access token."
            )
        if response.status_code == 403:
            permission = (
                "w_member_social"
                if author_type == "person"
                else "w_organization_social and an eligible organization role"
            )
            raise PlatformAuthError(
                f"Access forbidden (HTTP 403): LinkedIn {permission} permission "
                "or required product access may be missing."
            )

        if response.status_code != 201:
            self._check_response(response)
            raise PlatformError(
                f"Unexpected response: LinkedIn returned HTTP "
                f"{response.status_code} instead of 201."
            )
        post_urn = response.headers.get("x-restli-id")
        if not post_urn or _POST_URN.fullmatch(post_urn) is None:
            raise PlatformError("LinkedIn did not return a post ID.")
        return PostOutcome(
            posted_url=(
                "https://www.linkedin.com/feed/update/"
                f"{quote(post_urn, safe=':')}/"
            ),
            public_access=True,
        )
