"""LinkedIn (Posts API) integration."""

import httpx

from app.platforms.base import BasePlatform, PlatformAuthError, PlatformError, PostOutcome
from app.utils.text import escape_little_text


class LinkedInPlatform(BasePlatform):
    """Publishes the message as a public post on a LinkedIn member profile.

    Docs: https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api
    Auth: OAuth 2.0 member access token with the ``w_member_social`` permission
          ("Share on LinkedIn" product). The author is a ``urn:li:person:...`` URN.
    """

    name = "LinkedIn"
    API_URL = "https://api.linkedin.com/rest/posts"

    @property
    def credentials(self):
        return {
            "LINKEDIN_ACCESS_TOKEN": self._settings.linkedin_access_token,
            "LINKEDIN_AUTHOR_URN": self._settings.linkedin_author_urn,
        }

    async def _publish(self, message: str, client: httpx.AsyncClient) -> PostOutcome:
        headers = {
            "Authorization": f"Bearer {self._settings.linkedin_access_token}",
            "Linkedin-Version": self._settings.linkedin_api_version,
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

        # Map specific HTTP errors before the generic handler.
        if response.status_code == 401:
            raise PlatformAuthError(
                "Authentication failed (HTTP 401): invalid or expired LinkedIn access token."
            )
        if response.status_code == 403:
            raise PlatformAuthError(
                "Access forbidden (HTTP 403): LinkedIn w_member_social permission "
                "or Share on LinkedIn product may be missing."
            )
        if response.status_code == 429:
            raise PlatformError("Rate limit exceeded (HTTP 429): LinkedIn rate limit reached.")

        self._check_response(response)

        # A successful create returns 201 with the new post URN in a header.
        post_urn = response.headers.get("x-restli-id")
        if not post_urn:
            raise PlatformError("LinkedIn did not return a post ID.")
        return PostOutcome(
            posted_url=f"https://www.linkedin.com/feed/update/{post_urn}/",
            public_access=True,
        )
