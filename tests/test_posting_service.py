"""Tests for PostingService (no real API calls)."""

import asyncio

import httpx
import pytest

import app.services.posting_service as posting_service_module
from app.config import Settings
from app.platforms import PLATFORM_CLASSES
from app.platforms.base import PlatformAuthError, PlatformError
from app.services.posting_service import (
    MESSAGE_ALL_FAILED,
    MESSAGE_ALL_OK,
    MESSAGE_NO_PLATFORMS,
    MESSAGE_PARTIAL,
    PostingService,
    get_posting_service,
)
from tests.fakes import ExplodingPlatform, FakePlatform

MESSAGE = "Check out our platform https://example.com"
RESULT_FIELDS = {"platform", "status", "posted_url", "public_access", "date", "time", "error", "uncertain"}


def publish(platforms):
    return asyncio.run(PostingService(platforms).publish(MESSAGE))


def statuses(response):
    return [result.status for result in response.results]


def test_all_platforms_succeed():
    platforms = [FakePlatform(f"P{i}") for i in range(5)]
    response = publish(platforms)

    assert all(p.calls == [MESSAGE] for p in platforms)
    assert [r.platform for r in response.results] == ["P0", "P1", "P2", "P3", "P4"]
    assert statuses(response) == ["success"] * 5
    assert response.success is True
    assert response.message == MESSAGE_ALL_OK


def test_one_platform_fails_and_others_succeed():
    platforms = [
        FakePlatform("P1"),
        FakePlatform("P2", error=PlatformAuthError("Authentication failed (HTTP 401).")),
        FakePlatform("P3"),
    ]
    response = publish(platforms)

    assert all(p.calls == [MESSAGE] for p in platforms)  # everyone was attempted
    assert statuses(response) == ["success", "failed", "success"]
    assert response.results[1].error == "Authentication failed (HTTP 401)."
    assert response.success is True  # at least one platform succeeded
    assert response.message == MESSAGE_PARTIAL


def test_multiple_platforms_fail():
    platforms = [
        FakePlatform("P1", error=PlatformError("API error (HTTP 500).")),
        FakePlatform("P2"),
        FakePlatform("P3", error=PlatformError("Rate limit exceeded (HTTP 429).")),
        FakePlatform("P4"),
        FakePlatform("P5", configured=False),
    ]
    response = publish(platforms)

    assert statuses(response) == ["failed", "success", "failed", "success", "failed"]
    assert response.success is True
    assert response.message == MESSAGE_PARTIAL


def test_all_platforms_fail():
    platforms = [FakePlatform(f"P{i}", error=PlatformError("down")) for i in range(5)]
    response = publish(platforms)

    assert statuses(response) == ["failed"] * 5
    assert len(response.results) == 5
    assert response.success is False
    assert response.message == MESSAGE_ALL_FAILED


def test_missing_credentials_are_failed_not_success_and_make_no_attempt():
    unconfigured = FakePlatform("P2", configured=False)
    response = publish([FakePlatform("P1"), unconfigured])

    assert unconfigured.calls == []  # the platform was never contacted
    failed = response.results[1]
    assert failed.status == "failed"
    assert failed.posted_url is None and failed.date is None and failed.time is None
    assert failed.error.startswith("Platform credentials are not configured.")
    assert "FAKE_TOKEN" in failed.error  # names the variable, never a value
    assert response.results[0].status == "success"


def test_every_platform_unconfigured_is_a_failure():
    response = publish([FakePlatform(f"P{i}", configured=False) for i in range(5)])
    assert response.success is False
    assert response.message == MESSAGE_ALL_FAILED


def test_authentication_error():
    response = publish([
        FakePlatform("P1", error=PlatformAuthError("Authentication failed (HTTP 401): bad key")),
        FakePlatform("P2"),
    ])
    assert response.results[0].error == "Authentication failed (HTTP 401): bad key"
    assert response.results[1].status == "success"


def test_network_error_is_reported_without_internal_details():
    response = publish([
        FakePlatform("P1", error=httpx.ConnectError("https://secret-host.internal refused")),
        FakePlatform("P2"),
    ])
    assert response.results[0].status == "failed"
    assert response.results[0].error == "Network error (ConnectError)."
    assert response.results[1].status == "success"


def test_timeout_error():
    response = publish([FakePlatform("P1", error=httpx.ReadTimeout("slow")), FakePlatform("P2")])
    assert response.results[0].error == "Request timed out."
    assert response.results[1].status == "success"


def test_platform_exceeding_the_overall_deadline_is_failed_and_others_continue():
    slow = FakePlatform("Slow", delay=2, settings=Settings(platform_timeout_seconds=0.05))
    response = publish([FakePlatform("P1"), slow, FakePlatform("P3")])

    assert statuses(response) == ["success", "failed", "success"]
    assert response.results[1].error == "Request timed out."


def test_unexpected_exception_inside_a_platform_is_contained():
    response = publish([FakePlatform("P1"), FakePlatform("P2", error=RuntimeError("bug")), FakePlatform("P3")])

    assert statuses(response) == ["success", "failed", "success"]
    assert response.results[1].error == "Unexpected error (RuntimeError)."


def test_service_safety_net_when_post_message_itself_raises():
    response = publish([FakePlatform("P1"), ExplodingPlatform("P2"), FakePlatform("P3")])

    assert statuses(response) == ["success", "failed", "success"]
    assert response.results[1].error == "Unexpected error (RuntimeError)."


def test_result_format_is_consistent():
    response = publish([FakePlatform("Ok"), FakePlatform("Bad", error=PlatformError("nope"))])
    for result in response.results:
        assert set(result.model_dump().keys()) == RESULT_FIELDS

    ok, bad = response.results
    assert ok.status == "success" and ok.posted_url and ok.public_access is True
    assert ok.date is not None and ok.time is not None and ok.error is None
    assert bad.status == "failed" and bad.posted_url is None and bad.public_access is False
    assert bad.date is None and bad.time is None and bad.error == "nope"


def test_no_platforms_is_not_a_success():
    response = publish([])
    assert response.success is False
    assert response.message == MESSAGE_NO_PLATFORMS
    assert response.results == []


def test_service_initializes_with_platforms_and_dependency_uses_registry(monkeypatch):
    configured_settings = Settings(devto_api_key="test-key")
    monkeypatch.setattr(posting_service_module, "settings", configured_settings)

    service = get_posting_service()

    assert isinstance(service, PostingService)
    assert len(service._platforms) == len(PLATFORM_CLASSES)
    assert service._platforms[0].credentials["DEVTO_API_KEY"] == "test-key"


def test_application_and_dependency_imports():
    from app.main import app

    assert app is not None
    assert callable(get_posting_service)


@pytest.mark.parametrize("succeeded, total, expected", [
    (5, 5, (True, MESSAGE_ALL_OK)),
    (3, 5, (True, MESSAGE_PARTIAL)),
    (1, 5, (True, MESSAGE_PARTIAL)),
    (0, 5, (False, MESSAGE_ALL_FAILED)),
    (0, 0, (False, MESSAGE_NO_PLATFORMS)),
])
def test_success_rule(succeeded, total, expected):
    assert PostingService._summarize(succeeded, total) == expected
