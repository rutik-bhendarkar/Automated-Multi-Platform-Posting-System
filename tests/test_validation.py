"""Tests for POST /posting input validation."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.posting_service import PostingService, get_posting_service
from app.validators.message_validator import (
    ERROR_EMPTY,
    ERROR_INVALID_URL,
    ERROR_TOO_LONG,
    ERROR_URL_COUNT,
    validate_message,
    is_valid_url,
)
from tests.fakes import FakePlatform

client = TestClient(app)


def post_message(message):
    return client.post("/posting", json={"message": message})


def post_with_platforms(message, platforms):
    """POST through the API with specific platforms and capture their calls."""
    service = PostingService(list(platforms))
    app.dependency_overrides[get_posting_service] = lambda: service
    try:
        return client.post("/posting", json={"message": message})
    finally:
        app.dependency_overrides.clear()


def first_error(response) -> str:
    return response.json()["details"][0]["message"]


def first_error(response) -> str:
    return response.json()["details"][0]["message"]


# ---------- Valid input ----------

def test_valid_message_with_one_url():
    response = post_message(
        "Check out our latest business platform and grow your online visibility. "
        "https://example.com"
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert len(body["results"]) == 2  # the two fake platforms from conftest.py


def test_valid_http_url():
    assert post_message("Visit our site http://example.com").status_code == 200


def test_valid_https_url():
    assert post_message("Visit our site https://example.com").status_code == 200


def test_url_with_path_and_trailing_period():
    assert post_message("Read more at https://example.com/blog/post-1?ref=x.").status_code == 200


def test_message_of_exactly_200_characters_is_valid():
    url = "https://example.com"
    message = "a" * (200 - len(url) - 1) + " " + url
    assert len(message) == 200
    assert post_message(message).status_code == 200


# ---------- Invalid input ----------

def test_message_longer_than_200_characters():
    message = "a" * 190 + " https://example.com"
    assert len(message) > 200
    response = post_message(message)
    assert response.status_code == 422
    assert first_error(response) == ERROR_TOO_LONG


@pytest.mark.parametrize("message", ["", "   ", "\n\t "])
def test_empty_message(message):
    response = post_message(message)
    assert response.status_code == 422
    assert first_error(response) == ERROR_EMPTY


def test_message_with_no_url():
    response = post_message("Check our website")
    assert response.status_code == 422
    assert first_error(response) == ERROR_URL_COUNT


def test_message_with_two_urls():
    response = post_message("Visit https://example.com and https://google.com")
    assert response.status_code == 422
    assert first_error(response) == ERROR_URL_COUNT


@pytest.mark.parametrize(
    "message",
    [
        "Visit example.com today",
        "Visit www.example.com today",
        "Visit ftp://example.com today",
        "Visit https://not-a-valid-url today",
        "Visit https:// today",
        "Visit http://exa_mple.com today",
    ],
)
def test_message_with_invalid_url(message):
    response = post_message(message)
    assert response.status_code == 422
    assert first_error(response) == ERROR_INVALID_URL


# ---------- Request shape ----------

def test_platform_field_is_rejected():
    response = client.post(
        "/posting",
        json={"message": "Hello https://example.com", "platform": "twitter"},
    )
    assert response.status_code == 422
    detail = response.json()["details"][0]
    assert detail["field"] == "platform"
    assert "handled internally" in detail["message"]


def test_missing_message_field():
    response = client.post("/posting", json={})
    assert response.status_code == 422
    assert response.json()["details"][0]["field"] == "message"


def test_message_must_be_a_string():
    assert post_message(12345).status_code == 422


# ---------- Validator helper ----------

@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://example.com", True),
        ("http://example.com", True),
        ("https://sub.example.co.uk/path?q=1", True),
        ("example.com", False),
        ("www.example.com", False),
        ("not-a-valid-url", False),
        ("https://localhost", False),
    ],
)
def test_is_valid_url(url, expected):
    assert is_valid_url(url) is expected


# ---------- Unicode ----------


def test_unicode_message_is_valid():
    response = post_message("Café ☕ – visit https://example.com")
    assert response.status_code == 200


def test_unicode_message_is_posted_as_is():
    platform = FakePlatform("A")
    response = post_with_platforms("Café ☕ https://example.com", [platform])
    assert response.status_code == 200
    assert platform.calls == ["Café ☕ https://example.com"]


# ---------- URL punctuation and parentheses ----------


@pytest.mark.parametrize(
    "message, expected_url",
    [
        # Trailing sentence punctuation is stripped.
        ("Read more at https://example.com/blog/post-1?ref=x.", "https://example.com/blog/post-1?ref=x"),
        ("Visit https://example.com.", "https://example.com"),
        ("See https://example.com)! Really.", "https://example.com"),
        ("(https://example.com)", "https://example.com"),
        # Balanced brackets inside a URL are kept intact.
        (
            "See https://en.wikipedia.org/wiki/Python_(programming_language)",
            "https://en.wikipedia.org/wiki/Python_(programming_language)",
        ),
        ("Check https://example.com/a(b)c).", "https://example.com/a(b)c"),
    ],
)
def test_url_punctuation_and_parentheses(message, expected_url):
    platform = FakePlatform("A")
    response = post_with_platforms(message, [platform])
    assert response.status_code == 200
    # The posted message is the validator-trimmed message, and the URL inside
    # it is cleaned exactly as expected.
    assert platform.calls == [validate_message(message)]
    assert expected_url in platform.calls[0]


@pytest.mark.parametrize("message", [
    "Visit https://example.com:99999/path",
    "Visit https://example.com:abc/path",
    "Visit https://example.com:-1/path",
    "Visit https://exa_mple.com today",
    "Visit https://-example.com today",
    "Visit https://example..com today",
    "Visit https://example.-com today",
    "Visit https://localhost today",
    "Visit ftp://example.com today",
    "Visit example.com today",
    "Visit www.example.com today",
    "Visit https:// today",
])
def test_suspicious_and_malformed_urls_are_rejected(message):
    response = post_message(message)
    assert response.status_code == 422
    assert first_error(response) == ERROR_INVALID_URL


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://example.com:8080/path", True),
        ("https://example.com:80/", True),
        ("https://sub.example.co.uk/path?q=1&x=2", True),
        ("https://xn--nksb6a.example", True),
        ("http://127.0.0.1", False),
        ("https://example.com:0", True),
    ],
)
def test_is_valid_url_extended(url, expected):
    assert is_valid_url(url) is expected
