"""End-to-end tests: POST /posting -> PostingService -> the five REAL platform
classes, with every HTTP request answered by an in-memory mock transport."""

import json
import logging

import httpx
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.platforms import PLATFORM_CLASSES
from app.services.posting_service import (
    MESSAGE_ALL_FAILED,
    MESSAGE_ALL_OK,
    MESSAGE_PARTIAL,
    PostingService,
    get_posting_service,
)
from tests.fakes import ALL_CREDENTIALS, build_real_platforms, route

VALID = {"message": "Check out our latest business platform. https://example.com"}
PLATFORM_NAMES = ["DEV Community", "Mastodon", "Bluesky", "Telegram", "LinkedIn"]


def post(settings, handler):
    service = PostingService(build_real_platforms(settings, handler))
    app.dependency_overrides[get_posting_service] = lambda: service
    return TestClient(app).post("/posting", json=VALID)


def boom(request):
    raise httpx.ConnectError("connection refused")


def test_five_real_platforms_are_registered():
    assert len(PLATFORM_CLASSES) >= 5


def test_all_five_platforms_succeed():
    response = post(Settings(**ALL_CREDENTIALS), route())

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True and body["message"] == MESSAGE_ALL_OK
    assert [r["platform"] for r in body["results"]] == PLATFORM_NAMES
    assert all(r["status"] == "success" and r["error"] is None for r in body["results"])
    assert [r["posted_url"] for r in body["results"]] == [
        "https://dev.to/me/post-1",
        "https://mastodon.example/@me/1",
        "https://bsky.app/profile/me.bsky.social/post/3kxyz",
        "https://t.me/mychannel/42",
        "https://www.linkedin.com/feed/update/urn:li:share:123/",
    ]


def test_mixed_failures_are_isolated_per_platform():
    overrides = {
        "dev.to": lambda r: httpx.Response(401, json={"error": "unauthorized"}),
        "mastodon.example": lambda r: httpx.Response(429, json={"error": "Too many requests"}),
        "api.telegram.org": boom,
        "api.linkedin.com": lambda r: httpx.Response(403, json={"message": "Not enough permissions"}),
    }
    response = post(Settings(**ALL_CREDENTIALS), route(overrides))

    body = response.json()
    assert response.status_code == 200
    assert body["success"] is True and body["message"] == MESSAGE_PARTIAL
    by_name = {r["platform"]: r for r in body["results"]}
    assert by_name["Bluesky"]["status"] == "success"
    assert by_name["DEV Community"]["error"].startswith("Authentication failed (HTTP 401)")
    assert by_name["Mastodon"]["error"].startswith("Rate limit exceeded (HTTP 429)")
    assert by_name["Telegram"]["error"] == "Network error (ConnectError)."
    assert by_name["LinkedIn"]["error"].startswith("Access forbidden (HTTP 403)")
    for name in ("DEV Community", "Mastodon", "Telegram", "LinkedIn"):
        failed = by_name[name]
        assert failed["status"] == "failed" and failed["posted_url"] is None
        assert failed["public_access"] is False and failed["date"] is None


def test_all_five_platforms_fail():
    overrides = {host: boom for host in ("dev.to", "mastodon.example", "bsky.social", "api.telegram.org", "api.linkedin.com")}
    response = post(Settings(**ALL_CREDENTIALS), route(overrides))

    body = response.json()
    assert body["success"] is False and body["message"] == MESSAGE_ALL_FAILED
    assert [r["status"] for r in body["results"]] == ["failed"] * 5


def test_no_credentials_means_no_http_calls_and_no_fake_success():
    calls = []
    response = post(Settings(), route(calls=calls))  # empty settings: nothing configured

    body = response.json()
    assert calls == []  # not a single request was made
    assert body["success"] is False and body["message"] == MESSAGE_ALL_FAILED
    assert len(body["results"]) == 5
    for result in body["results"]:
        assert result["status"] == "failed"
        assert result["posted_url"] is None and result["date"] is None
        assert result["error"].startswith("Platform credentials are not configured.")


def test_2xx_without_confirmation_is_not_reported_as_success():
    empty_ok = lambda r: httpx.Response(200, json={})  # 200, but no post URL / ID
    overrides = {
        "dev.to": empty_ok,
        "mastodon.example": empty_ok,
        "bsky.social": empty_ok,
        "api.telegram.org": empty_ok,
        "api.linkedin.com": lambda r: httpx.Response(200),
    }
    body = post(Settings(**ALL_CREDENTIALS), route(overrides)).json()

    assert body["success"] is False
    assert [r["status"] for r in body["results"]] == ["failed"] * 5


def test_credentials_never_appear_in_responses_or_logs(caplog):
    caplog.set_level(logging.DEBUG, logger="app")
    secrets_by_host = {  # the secret each platform could leak
        "dev.to": ALL_CREDENTIALS["devto_api_key"],
        "mastodon.example": ALL_CREDENTIALS["mastodon_access_token"],
        "bsky.social": ALL_CREDENTIALS["bluesky_app_password"],
        "api.telegram.org": ALL_CREDENTIALS["telegram_bot_token"],
        "api.linkedin.com": ALL_CREDENTIALS["linkedin_access_token"],
    }

    def echoing(secret):  # a misbehaving API that repeats the secret in its error
        return lambda r: httpx.Response(400, json={"message": f"bad request {secret}"})

    overrides = {host: echoing(secret) for host, secret in secrets_by_host.items()}
    failing = post(Settings(**ALL_CREDENTIALS), route(overrides))
    succeeding = post(Settings(**ALL_CREDENTIALS), route())  # also covers success logging

    assert [r["status"] for r in failing.json()["results"]] == ["failed"] * 5
    assert "***" in failing.text  # the secret was replaced, not dropped silently
    for text in (failing.text, succeeding.text, caplog.text):
        for secret in secrets_by_host.values():
            assert secret not in text
