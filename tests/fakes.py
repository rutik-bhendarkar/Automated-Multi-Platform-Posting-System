"""Test doubles and helpers. No test in this project makes real network calls."""

import asyncio
from typing import Callable, Dict, List, Optional

import httpx

from app.config import Settings
from app.platforms import PLATFORM_CLASSES
from app.platforms.base import BasePlatform, PostOutcome

# Obviously fake values used to fill every platform's settings in tests.
ALL_CREDENTIALS = dict(
    devto_api_key="devto-secret-key",
    mastodon_instance_url="https://mastodon.example",
    mastodon_access_token="mastodon-secret-token",
    bluesky_handle="me.bsky.social",
    bluesky_app_password="bsky-app-password",
    telegram_bot_token="123456:TELEGRAM-SECRET",
    telegram_chat_id="@mychannel",
    linkedin_access_token="linkedin-secret-token",
    linkedin_author_urn="urn:li:person:abc123",
)


class FakePlatform(BasePlatform):
    """A platform whose behaviour is controlled by the test."""

    def __init__(
        self,
        name: str,
        *,
        error: Optional[Exception] = None,
        configured: bool = True,
        delay: float = 0.0,
        settings: Optional[Settings] = None,
    ) -> None:
        super().__init__(settings or Settings())
        self.name = name
        self._error = error
        self._configured = configured
        self._delay = delay
        self.calls: List[str] = []

    @property
    def credentials(self):
        return {"FAKE_TOKEN": "fake-token-value" if self._configured else ""}

    async def _publish(self, message, client):
        self.calls.append(message)
        if self._delay:
            await asyncio.sleep(self._delay)
        if self._error is not None:
            raise self._error
        return PostOutcome(posted_url=f"https://example.com/{self.name}/1", public_access=True)


class ExplodingPlatform(FakePlatform):
    """Breaks the contract on purpose: post_message itself raises."""

    async def post_message(self, message):
        self.calls.append(message)
        raise RuntimeError("boom")


# ---------- Mocked HTTP responses for the five real platforms ----------

def _bluesky(request: httpx.Request) -> httpx.Response:
    if request.url.path.endswith("createSession"):
        return httpx.Response(
            200,
            json={
                "accessJwt": "jwt-123",
                "refreshJwt": "refresh-123",
                "did": "did:plc:abc",
                "handle": "me.bsky.social",
            },
        )
    return httpx.Response(200, json={"uri": "at://did:plc:abc/app.bsky.feed.post/3kxyz", "cid": "c"})


HAPPY_HANDLERS: Dict[str, Callable[[httpx.Request], httpx.Response]] = {
    "dev.to": lambda r: httpx.Response(201, json={"url": "https://dev.to/me/post-1", "published": True}),
    "mastodon.example": lambda r: httpx.Response(
        200,
        json={
            "id": "123",
            "url": "https://mastodon.example/@me/1",
            "visibility": "public",
        },
    ),
    "bsky.social": _bluesky,
    "api.telegram.org": lambda r: httpx.Response(
        200,
        json={
            "ok": True,
            "result": {
                "message_id": 42,
                "chat": {"id": -100, "type": "channel", "username": "mychannel"},
            },
        },
    ),
    "api.linkedin.com": lambda r: httpx.Response(201, headers={"x-restli-id": "urn:li:share:123"}),
}


def route(overrides=None, calls: Optional[List[str]] = None) -> Callable[[httpx.Request], httpx.Response]:
    """Build one MockTransport handler that answers per host.

    ``overrides`` replaces the happy-path handler for given hosts; ``calls``
    (if given) records every host that receives a request.
    """
    handlers = {**HAPPY_HANDLERS, **(overrides or {})}

    def handler(request: httpx.Request) -> httpx.Response:
        if calls is not None:
            calls.append(request.url.host)
        if request.url.host not in handlers:
            raise AssertionError(f"Unexpected host in test: {request.url.host}")
        return handlers[request.url.host](request)

    return handler


def build_real_platforms(settings: Settings, handler) -> List[BasePlatform]:
    """The five real platform classes, wired to an in-memory HTTP transport."""
    transport = httpx.MockTransport(handler)
    return [platform_class(settings, transport=transport) for platform_class in PLATFORM_CLASSES]
