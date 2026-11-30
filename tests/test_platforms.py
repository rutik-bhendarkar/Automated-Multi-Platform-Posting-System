"""Tests for the real platform integrations using httpx.MockTransport.

Every HTTP call is answered by an in-memory handler, so nothing leaves the machine.
"""

import asyncio
import json
from urllib.parse import parse_qs

import httpx
import pytest

from app.config import Settings
from app.platforms import (
    PLATFORM_CLASSES,
    BasePlatform,
    BlueskyPlatform,
    DevToPlatform,
    LinkedInPlatform,
    MastodonPlatform,
    TelegramPlatform,
    build_platforms,
)
from app.utils.text import build_title, escape_little_text, utf8_byte_range
from tests.fakes import ALL_CREDENTIALS

MESSAGE = "Check out our platform https://example.com"
TELEGRAM_TOKEN = ALL_CREDENTIALS["telegram_bot_token"]


def run(coro):
    return asyncio.run(coro)


def make(platform_class, handler, **overrides):
    settings = Settings(**{**ALL_CREDENTIALS, **overrides})
    return platform_class(settings, transport=httpx.MockTransport(handler))


# ---------------- DEV Community ----------------

def test_devto_success():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["api_key"] = request.headers["api-key"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(201, json={"url": "https://dev.to/me/post-1", "published": True})

    result = run(make(DevToPlatform, handler).post_message(MESSAGE))

    assert result.status == "success"
    assert result.posted_url == "https://dev.to/me/post-1"
    assert result.public_access is True
    assert result.date is not None and result.time is not None and result.error is None
    assert seen["url"] == "https://dev.to/api/articles"
    assert seen["api_key"] == "devto-secret-key"
    assert seen["body"]["article"]["title"] == "Check out our platform"
    assert seen["body"]["article"]["body_markdown"] == MESSAGE
    assert seen["body"]["article"]["published"] is True


def test_devto_unpublished_article_is_not_success():
    def handler(request):
        return httpx.Response(201, json={"url": "https://dev.to/me/draft", "published": False})

    result = run(make(DevToPlatform, handler).post_message(MESSAGE))

    assert result.status == "failed"
    assert result.posted_url is None


def test_devto_response_without_url_is_a_failure():
    result = run(make(DevToPlatform, lambda r: httpx.Response(201, json={})).post_message(MESSAGE))

    assert result.status == "failed"
    assert result.error.startswith("Unexpected response")


def test_devto_requires_explicit_published_confirmation_and_valid_url():
    responses = [
        httpx.Response(201, json={"url": "https://dev.to/me/draft", "published": False}),
        httpx.Response(201, json={"url": "https://dev.to/me/post"}),
        httpx.Response(201, json={"url": "not-a-url", "published": True}),
        httpx.Response(200, json={"url": "https://dev.to/me/post", "published": True}),
    ]

    for response in responses:
        result = run(
            make(DevToPlatform, lambda request, item=response: item).post_message(MESSAGE)
        )
        assert result.status == "failed"
        assert result.posted_url is None


def test_devto_missing_api_key_makes_no_request():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(201, json={})

    result = run(
        DevToPlatform(Settings(), transport=httpx.MockTransport(handler)).post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert "DEVTO_API_KEY" in result.error
    assert calls == []


# ---------------- Mastodon ----------------

def test_mastodon_success_and_url_normalisation():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["content_type"] = request.headers["content-type"]
        seen["body"] = parse_qs(request.content.decode())
        return httpx.Response(
            200,
            json={
                "id": "123",
                "url": "https://mastodon.example/@me/1",
                "visibility": "public",
            },
        )

    platform = make(MastodonPlatform, handler, mastodon_instance_url="mastodon.example/")
    result = run(platform.post_message(MESSAGE))

    assert result.status == "success"
    assert result.posted_url == "https://mastodon.example/@me/1"
    assert result.public_access is True
    assert seen["url"] == "https://mastodon.example/api/v1/statuses"
    assert seen["auth"] == "Bearer mastodon-secret-token"
    assert seen["content_type"].startswith("application/x-www-form-urlencoded")
    assert seen["body"] == {"status": [MESSAGE], "visibility": ["public"]}


def test_mastodon_non_public_visibility_is_reported():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "id": "124",
                "url": "https://mastodon.example/@me/2",
                "visibility": "unlisted",
            },
        )

    result = run(make(MastodonPlatform, handler).post_message(MESSAGE))

    assert result.status == "success" and result.public_access is False


def test_mastodon_validation_error_detail_is_returned():
    def handler(request):
        return httpx.Response(422, json={"error": "Validation failed: Text is too long"})

    result = run(make(MastodonPlatform, handler).post_message(MESSAGE))

    assert result.status == "failed"
    assert "Validation failed (HTTP 422)" in result.error
    assert "Text is too long" in result.error


def test_mastodon_response_without_url_is_a_failure():
    result = run(
        make(
            MastodonPlatform,
            lambda r: httpx.Response(200, json={"id": "123", "visibility": "public"}),
        ).post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert result.error.startswith("Unexpected response")


@pytest.mark.parametrize("visibility", ["public", "unlisted", "private", "direct"])
def test_mastodon_sends_each_supported_visibility(visibility):
    seen = {}

    def handler(request):
        seen["body"] = parse_qs(request.content.decode())
        return httpx.Response(
            200,
            json={
                "id": "123",
                "url": "https://mastodon.example/@me/1",
                "visibility": visibility,
            },
        )

    result = run(
        make(MastodonPlatform, handler, mastodon_visibility=visibility).post_message(MESSAGE)
    )

    assert result.status == "success"
    assert seen["body"]["visibility"] == [visibility]
    assert result.public_access is (visibility == "public")


def test_mastodon_invalid_visibility_fails_without_sending_request():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={})

    result = run(
        make(MastodonPlatform, handler, mastodon_visibility="everyone").post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert "Invalid MASTODON_VISIBILITY" in result.error
    assert calls == []


def test_mastodon_rejects_malformed_instance_url():
    result = run(
        make(
            MastodonPlatform,
            lambda request: httpx.Response(200, json={}),
            mastodon_instance_url="https://mastodon.example/path",
        ).post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert "Invalid MASTODON_INSTANCE_URL" in result.error


# ---------------- Bluesky ----------------

def test_bluesky_success_with_link_facet():
    calls, records = [], []

    def handler(request):
        calls.append(request.url.path)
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
        assert request.headers["authorization"] == "Bearer jwt-123"
        records.append(json.loads(request.content))
        return httpx.Response(200, json={"uri": "at://did:plc:abc/app.bsky.feed.post/3kxyz", "cid": "c"})

    message = "Café ☕ visit https://example.com"  # non-ASCII text before the URL
    result = run(make(BlueskyPlatform, handler).post_message(message))

    assert result.status == "success"
    assert result.posted_url == "https://bsky.app/profile/me.bsky.social/post/3kxyz"
    assert result.public_access is True
    assert calls == ["/xrpc/com.atproto.server.createSession", "/xrpc/com.atproto.repo.createRecord"]

    body = records[0]
    assert body["repo"] == "did:plc:abc" and body["collection"] == "app.bsky.feed.post"
    facet = body["record"]["facets"][0]
    start, end = facet["index"]["byteStart"], facet["index"]["byteEnd"]
    assert message.encode("utf-8")[start:end] == b"https://example.com"
    assert facet["features"][0]["uri"] == "https://example.com"


def test_bluesky_authentication_error_stops_before_posting():
    calls = []

    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(401, json={"error": "AuthenticationRequired", "message": "Invalid identifier or password"})

    result = run(make(BlueskyPlatform, handler).post_message(MESSAGE))

    assert result.status == "failed"
    assert "Authentication failed" in result.error
    assert "Invalid identifier or password" not in result.error
    assert calls == ["/xrpc/com.atproto.server.createSession"]


def test_bluesky_incomplete_session_response_is_a_failure():
    result = run(make(BlueskyPlatform, lambda r: httpx.Response(200, json={})).post_message(MESSAGE))

    assert result.status == "failed" and "incomplete session" in result.error


def test_bluesky_missing_post_uri_is_a_failure():
    def handler(request):
        if request.url.path.endswith("createSession"):
            return httpx.Response(
                200,
                json={
                    "accessJwt": "jwt",
                    "refreshJwt": "refresh",
                    "did": "did:plc:abc",
                    "handle": "me.bsky.social",
                },
            )
        return httpx.Response(200, json={})

    result = run(make(BlueskyPlatform, handler).post_message(MESSAGE))

    assert result.status == "failed"
    assert result.posted_url is None


@pytest.mark.parametrize(
    "field",
    ["accessJwt", "refreshJwt", "handle", "did"],
)
def test_bluesky_requires_complete_session(field):
    session = {
        "accessJwt": "jwt",
        "refreshJwt": "refresh",
        "handle": "me.bsky.social",
        "did": "did:plc:abc",
    }
    session.pop(field)

    result = run(
        make(
            BlueskyPlatform,
            lambda request: httpx.Response(200, json=session),
        ).post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert "incomplete session" in result.error


def test_bluesky_rejects_malformed_post_uri():
    def handler(request):
        if request.url.path.endswith("createSession"):
            return httpx.Response(
                200,
                json={
                    "accessJwt": "jwt",
                    "refreshJwt": "refresh",
                    "did": "did:plc:abc",
                    "handle": "me.bsky.social",
                },
            )
        return httpx.Response(
            200,
            json={"uri": "at://did:plc:other/app.bsky.feed.post/3kxyz", "cid": "cid"},
        )

    result = run(make(BlueskyPlatform, handler).post_message(MESSAGE))

    assert result.status == "failed"
    assert result.posted_url is None


@pytest.mark.parametrize(
    "identity",
    [
        {"did": "not-a-did", "handle": "me.bsky.social"},
        {"did": "did:plc:abc", "handle": "invalid-handle"},
    ],
)
def test_bluesky_rejects_invalid_session_identity(identity):
    session = {
        "accessJwt": "jwt",
        "refreshJwt": "refresh",
        **identity,
    }

    result = run(
        make(
            BlueskyPlatform,
            lambda request: httpx.Response(200, json=session),
        ).post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert "invalid session identity" in result.error


def test_bluesky_never_exposes_session_tokens_in_errors():
    access_token = "access-jwt-secret"

    def handler(request):
        if request.url.path.endswith("createSession"):
            return httpx.Response(
                200,
                json={
                    "accessJwt": access_token,
                    "refreshJwt": "refresh-jwt-secret",
                    "did": "did:plc:abc",
                    "handle": "me.bsky.social",
                },
            )
        return httpx.Response(401, json={"message": access_token})

    result = run(make(BlueskyPlatform, handler).post_message(MESSAGE))

    assert result.status == "failed"
    assert access_token not in result.error
    assert "refresh-jwt-secret" not in result.error


# ---------------- Telegram ----------------

def test_telegram_success_public_channel():
    seen = {}

    def handler(request):
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 42, "chat": {"id": -100, "type": "channel", "username": "mychannel"}}})

    result = run(make(TelegramPlatform, handler).post_message(MESSAGE))

    assert result.status == "success"
    assert result.posted_url == "https://t.me/mychannel/42"
    assert result.public_access is True
    assert seen["path"] == f"/bot{TELEGRAM_TOKEN}/sendMessage"
    assert seen["body"] == {"chat_id": "@mychannel", "text": MESSAGE}


def test_telegram_private_chat_has_no_public_url():
    def handler(request):
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 7, "chat": {"id": -100, "type": "channel"}}})

    result = run(make(TelegramPlatform, handler).post_message(MESSAGE))

    assert result.status == "success"
    assert result.posted_url is None and result.public_access is False


@pytest.mark.parametrize("body", [
    {"ok": False, "description": "Bad Request: chat not found"},
    {"ok": False, "error_code": 401, "description": "Unauthorized"},
    {"ok": True, "result": {}},
    {"ok": True},
])
def test_telegram_unconfirmed_responses_are_failures(body):
    result = run(make(TelegramPlatform, lambda r: httpx.Response(200, json=body)).post_message(MESSAGE))

    assert result.status == "failed" and result.posted_url is None


def test_telegram_forbidden_when_bot_is_not_admin():
    def handler(request):
        return httpx.Response(403, json={"ok": False, "error_code": 403, "description": "Forbidden: bot is not a member of the channel chat"})

    result = run(make(TelegramPlatform, handler).post_message(MESSAGE))

    assert result.status == "failed"
    assert "Access forbidden (HTTP 403)" in result.error


def test_telegram_http_rate_limit_includes_retry_after_without_retrying():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(
            429,
            json={"ok": False},
            headers={"Retry-After": "9"},
        )

    result = run(make(TelegramPlatform, handler).post_message(MESSAGE))

    assert result.status == "failed"
    assert "Rate limit exceeded (HTTP 429)" in result.error
    assert "Retry after 9 seconds" in result.error
    assert len(calls) == 1


def test_telegram_api_rate_limit_includes_retry_after():
    response = httpx.Response(
        200,
        json={
            "ok": False,
            "error_code": 429,
            "description": "Too Many Requests",
            "parameters": {"retry_after": 12},
        },
    )

    result = run(make(TelegramPlatform, lambda request: response).post_message(MESSAGE))

    assert result.status == "failed"
    assert "Retry after 12 seconds" in result.error


def test_telegram_rejects_non_object_result_and_invalid_message_id():
    for result_body in (
        [],
        {"message_id": True, "chat": {"id": 1, "type": "private"}},
        {"message_id": 0, "chat": {"id": 1, "type": "private"}},
        {"message_id": 7, "chat": []},
        {"message_id": 7, "chat": {"id": 1, "type": "unknown"}},
    ):
        response = httpx.Response(200, json={"ok": True, "result": result_body})
        result = run(
            make(TelegramPlatform, lambda request, item=response: item).post_message(MESSAGE)
        )
        assert result.status == "failed"
        assert result.posted_url is None


@pytest.mark.parametrize("chat_id", ["0", "not-a-chat", "@x"])
def test_telegram_invalid_chat_id_fails_without_request(chat_id):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={})

    result = run(
        make(TelegramPlatform, handler, telegram_chat_id=chat_id).post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert "Invalid TELEGRAM_CHAT_ID" in result.error
    assert calls == []


# ---------------- LinkedIn ----------------

def test_linkedin_success_and_escaping():
    seen = {}

    def handler(request):
        seen["headers"] = request.headers
        seen["body"] = json.loads(request.content)
        return httpx.Response(201, headers={"x-restli-id": "urn:li:share:123"})

    message = "Tips (free) https://example.com/my_page"
    result = run(make(LinkedInPlatform, handler, linkedin_api_version="202611").post_message(message))

    assert result.status == "success"
    assert result.posted_url == "https://www.linkedin.com/feed/update/urn:li:share:123/"
    assert result.public_access is True
    assert seen["headers"]["authorization"] == "Bearer linkedin-secret-token"
    assert seen["headers"]["linkedin-version"] == "202611"
    assert seen["headers"]["x-restli-protocol-version"] == "2.0.0"
    body = seen["body"]
    assert body["author"] == "urn:li:person:abc123"
    assert body["visibility"] == "PUBLIC" and body["lifecycleState"] == "PUBLISHED"
    assert body["commentary"] == "Tips \\(free\\) https://example.com/my\\_page"


def test_linkedin_success_without_post_id_is_a_failure():
    result = run(make(LinkedInPlatform, lambda r: httpx.Response(201)).post_message(MESSAGE))

    assert result.status == "failed" and "did not return a post ID" in result.error


@pytest.mark.parametrize("post_id", ["not-a-urn", "urn:li:person:123", ""])
def test_linkedin_rejects_malformed_post_ids(post_id):
    result = run(
        make(
            LinkedInPlatform,
            lambda request: httpx.Response(201, headers={"x-restli-id": post_id}),
        ).post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert result.posted_url is None


def test_linkedin_rejects_invalid_author_urn_without_request():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(201, headers={"x-restli-id": "urn:li:share:123"})

    result = run(
        make(LinkedInPlatform, handler, linkedin_author_urn="urn:li:company:123")
        .post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert "Invalid LINKEDIN_AUTHOR_URN" in result.error
    assert calls == []


def test_linkedin_organization_author_explains_required_permission():
    result = run(
        make(
            LinkedInPlatform,
            lambda request: httpx.Response(403, json={"message": "forbidden"}),
            linkedin_author_urn="urn:li:organization:123",
        ).post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert "w_organization_social" in result.error


@pytest.mark.parametrize("version", ["202613", "202511"])
def test_linkedin_rejects_unsupported_version_without_request(version):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(201, headers={"x-restli-id": "urn:li:share:123"})

    result = run(
        make(LinkedInPlatform, handler, linkedin_api_version=version).post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert "Unsupported LINKEDIN_API_VERSION" in result.error
    assert calls == []


def test_linkedin_unsupported_version_response_is_a_failure():
    result = run(
        make(
            LinkedInPlatform,
            lambda request: httpx.Response(
                400,
                json={"message": "Unsupported version"},
            ),
        ).post_message(MESSAGE)
    )

    assert result.status == "failed"
    assert result.posted_url is None
    assert "HTTP 400" in result.error


# ---------------- Behaviour shared by every platform ----------------

@pytest.mark.parametrize("platform_class", PLATFORM_CLASSES)
@pytest.mark.parametrize("status, expected_prefix", [
    (401, "Authentication failed (HTTP 401)"),
    (403, "Access forbidden (HTTP 403)"),
    (409, "Conflict (HTTP 409)"),
    (422, "Validation failed (HTTP 422)"),
    (429, "Rate limit exceeded (HTTP 429)"),
    (500, "API error (HTTP 500)"),
])
def test_http_errors_are_reported(platform_class, status, expected_prefix):
    result = run(make(platform_class, lambda r: httpx.Response(status, json={"error": "nope"})).post_message(MESSAGE))

    assert result.status == "failed"
    assert result.error.startswith(expected_prefix)
    assert result.posted_url is None and result.public_access is False
    assert result.date is None and result.time is None


@pytest.mark.parametrize("platform_class", PLATFORM_CLASSES)
def test_network_error_is_reported(platform_class):
    def handler(request):
        raise httpx.ConnectError("connection refused")

    result = run(make(platform_class, handler).post_message(MESSAGE))

    assert result.status == "failed"
    assert result.error == "Network error (ConnectError)."


@pytest.mark.parametrize("platform_class", PLATFORM_CLASSES)
def test_timeout_is_reported(platform_class):
    def handler(request):
        raise httpx.ReadTimeout("too slow")

    result = run(make(platform_class, handler).post_message(MESSAGE))

    assert result.status == "failed"
    assert result.error == "Request timed out."


@pytest.mark.parametrize("platform_class", PLATFORM_CLASSES)
@pytest.mark.parametrize("response", [
    httpx.Response(200, text="<html>not json</html>"),
    httpx.Response(200, json=[]),
    httpx.Response(200, json={}),
])
def test_unexpected_response_formats_are_failures(platform_class, response):
    result = run(make(platform_class, lambda r: response).post_message(MESSAGE))

    assert result.status == "failed"
    assert result.error


@pytest.mark.parametrize("platform_class", PLATFORM_CLASSES)
def test_secrets_are_redacted_from_error_messages(platform_class):
    platform = make(platform_class, lambda r: None)
    secrets = [v for v in platform.credentials.values() if len(v) >= 4]

    def handler(request):
        return httpx.Response(400, json={"message": "Bad request " + " ".join(secrets)})

    result = run(make(platform_class, handler).post_message(MESSAGE))

    assert result.status == "failed"
    if platform_class is not BlueskyPlatform:
        assert "***" in result.error
    assert not any(secret in result.error for secret in secrets)


@pytest.mark.parametrize(
    "platform_class, variable",
    [
        (DevToPlatform, "DEVTO_API_KEY"),
        (MastodonPlatform, "MASTODON_ACCESS_TOKEN"),
        (BlueskyPlatform, "BLUESKY_APP_PASSWORD"),
        (TelegramPlatform, "TELEGRAM_BOT_TOKEN"),
        (LinkedInPlatform, "LINKEDIN_ACCESS_TOKEN"),
    ],
)
def test_missing_credentials_make_no_http_call(platform_class, variable):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={})

    platform = platform_class(Settings(), transport=httpx.MockTransport(handler))  # empty settings
    result = run(platform.post_message(MESSAGE))

    assert result.status == "failed"
    assert result.error.startswith("Platform credentials are not configured.")
    assert variable in result.error
    assert calls == []


def test_registry_builds_five_distinct_platforms():
    platforms = build_platforms(Settings())
    assert len(platforms) == 5
    assert all(isinstance(p, BasePlatform) for p in platforms)
    assert len({p.name for p in platforms}) == 5


# ---------------- Text helpers ----------------

def test_build_title_removes_url_and_truncates():
    assert build_title("Hello world https://example.com") == "Hello world"
    long_title = build_title("word " * 40 + "https://example.com")
    assert len(long_title) <= 80 and long_title.endswith("...")
    assert build_title("https://example.com") == "Explore example.com"
    assert build_title("   ") == "A new article"


def test_escape_little_text():
    assert escape_little_text("a_b (c) #d @e") == "a\\_b \\(c\\) \\#d \\@e"


def test_utf8_byte_range():
    text = "é https://x.io"
    start = text.index("https")
    assert utf8_byte_range(text, start, len(text)) == (3, 3 + len("https://x.io"))
