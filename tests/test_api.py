"""API-level tests for the FastAPI application (no real API calls)."""

import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.config import Settings
from app.main import app
from app.platforms.base import PlatformAuthError, PlatformError
from app.schemas import PostingResponse
from app.services.posting_service import (
    MESSAGE_ALL_FAILED,
    MESSAGE_ALL_OK,
    MESSAGE_PARTIAL,
    PostingService,
    get_posting_service,
)
from tests.fakes import ALL_CREDENTIALS, FakePlatform

client = TestClient(app)
VALID = {"message": "Check out our latest business platform. https://example.com"}
RESULT_FIELDS = {"platform", "status", "posted_url", "public_access", "date", "time", "error", "uncertain"}


def use_platforms(*platforms):
    service = PostingService(list(platforms))
    app.dependency_overrides[get_posting_service] = lambda: service
    return service


# ---------- Basic endpoints ----------

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "Automated Multi-Platform Posting System",
    }


def test_swagger_docs_and_openapi_are_available():
    assert client.get("/docs").status_code == 200
    assert "/posting" in client.get("/openapi.json").json()["paths"]


# ---------- Valid input ----------

def test_valid_request_returns_all_platform_results():
    use_platforms(*(FakePlatform(f"P{i}") for i in range(5)))

    response = client.post("/posting", json=VALID)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["message"] == MESSAGE_ALL_OK
    assert [r["platform"] for r in body["results"]] == ["P0", "P1", "P2", "P3", "P4"]
    PostingResponse.model_validate(body)  # response matches the declared schema


def test_response_schema_is_identical_for_success_and_failure():
    use_platforms(FakePlatform("Ok"), FakePlatform("Bad", error=PlatformAuthError("Authentication failed")))

    results = client.post("/posting", json=VALID).json()["results"]

    assert all(set(r.keys()) == RESULT_FIELDS for r in results)
    ok, bad = results
    assert ok["status"] == "success" and ok["error"] is None
    assert ok["posted_url"].startswith("https://") and ok["public_access"] is True
    assert len(ok["date"]) == 10 and len(ok["time"]) == 8  # YYYY-MM-DD and HH:MM:SS
    assert bad == {
        "platform": "Bad", "status": "failed", "posted_url": None,
        "public_access": False, "date": None, "time": None,
        "error": "Authentication failed", "uncertain": False,
    }


def test_partial_failure_is_http_200_with_success_true():
    use_platforms(FakePlatform("A"), FakePlatform("B", error=PlatformError("down")), FakePlatform("C"))

    response = client.post("/posting", json=VALID)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["message"] == MESSAGE_PARTIAL
    assert [r["status"] for r in body["results"]] == ["success", "failed", "success"]


def test_all_platforms_failing_is_http_200_with_success_false():
    use_platforms(*(FakePlatform(f"P{i}", error=PlatformError("down")) for i in range(5)))

    response = client.post("/posting", json=VALID)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is False
    assert body["message"] == MESSAGE_ALL_FAILED
    assert len(body["results"]) == 5


def test_input_is_trimmed_before_posting():
    platform = FakePlatform("A")
    use_platforms(platform)

    client.post("/posting", json={"message": "   Hello https://example.com   "})

    assert platform.calls == ["Hello https://example.com"]


# ---------- Invalid input ----------

@pytest.mark.parametrize(
    "payload, field",
    [
        ({"message": "Check our website"}, "message"),
        ({"message": "Visit https://a.com and https://b.com"}, "message"),
        ({"message": "Visit example.com"}, "message"),
        ({"message": ""}, "message"),
        ({"message": "    "}, "message"),
        ({"message": "a" * 200 + " https://example.com"}, "message"),
        ({"message": None}, "message"),
        ({}, "message"),
        ({"message": "Hi https://example.com", "platform": "linkedin"}, "platform"),
        ({"message": "Hi https://example.com", "platforms": ["a"]}, "platforms"),
    ],
)
def test_invalid_input_returns_422_and_never_reaches_platforms(payload, field):
    platform = FakePlatform("A")
    use_platforms(platform)

    response = client.post("/posting", json=payload)

    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert body["error"] == "Validation failed"
    assert body["details"][0]["field"] == field
    assert body["details"][0]["message"]
    assert platform.calls == []


def test_invalid_json_body_returns_422_with_clean_field():
    response = client.post("/posting", content="not json", headers={"Content-Type": "application/json"})

    assert response.status_code == 422
    assert response.json()["details"] == [
        {"field": "body", "message": "Request body is not valid JSON."}
    ]


def test_get_on_posting_is_405():
    assert client.get("/posting").status_code == 405


def test_platform_status_uses_loaded_settings_without_exposing_credentials(monkeypatch):
    configured = Settings(**ALL_CREDENTIALS)
    monkeypatch.setattr(main_module, "settings", configured)

    response = client.get("/platforms")

    assert response.status_code == 200
    platforms = response.json()["platforms"]
    assert [platform["name"] for platform in platforms] == [
        "DEV Community", "Mastodon", "Bluesky", "Telegram", "LinkedIn"
    ]
    assert all(platform["configured"] for platform in platforms)
    assert all(platform["status"] == "ready" for platform in platforms)
    assert not any(secret in response.text for secret in ALL_CREDENTIALS.values())

    monkeypatch.setattr(main_module, "settings", Settings(devto_api_key="test-only-secret"))
    response = client.get("/platforms")
    partial_platforms = response.json()["platforms"]
    assert partial_platforms[0]["configured"] is True
    assert partial_platforms[0]["status"] == "ready"
    assert all(not platform["configured"] for platform in partial_platforms[1:])
    assert all(
        platform["status"] == "missing_credentials"
        for platform in partial_platforms[1:]
    )
    assert "test-only-secret" not in response.text


def test_preview_reports_missing_credentials_from_loaded_settings(monkeypatch):
    configured = Settings(devto_api_key="test-only-secret")
    monkeypatch.setattr(main_module, "settings", configured)

    response = client.post("/posting/preview", json=VALID)

    assert response.status_code == 200
    previews = response.json()["preview"]
    assert previews[0] == {
        "platform": "DEV Community",
        "configured": True,
        "compatible": True,
        "warnings": [],
    }
    assert all(not preview["configured"] for preview in previews[1:])
    assert all(
        preview["warnings"] == ["Missing required credentials."]
        for preview in previews[1:]
    )
    assert "test-only-secret" not in response.text


def test_root_pytest_discovery_excludes_nested_application():
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert "ai-prospect-discovery" not in result.stdout
    assert "tests/test_api.py" in result.stdout


# ---------- Unexpected internal errors ----------

class BrokenService:
    async def publish(self, message):
        raise RuntimeError("internal-detail-that-must-not-leak")


def test_unexpected_error_returns_clean_500_without_details():
    app.dependency_overrides[get_posting_service] = lambda: BrokenService()

    response = TestClient(app, raise_server_exceptions=False).post("/posting", json=VALID)

    assert response.status_code == 500
    assert response.json() == {"success": False, "error": "Internal server error."}
    assert "internal-detail" not in response.text


def test_debug_setting_never_enables_starlette_debug_mode():
    """DEBUG=true must only change log verbosity; Starlette's debug mode would
    send exception details to clients. Checked in a fresh interpreter."""
    code = "from app.main import app; print(app.debug)"
    env = {**os.environ, "DEBUG": "true"}
    output = subprocess.run(
        [sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True
    ).stdout
    assert output.strip() == "False"
