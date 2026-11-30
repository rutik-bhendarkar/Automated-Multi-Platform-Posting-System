"""Tests for application configuration loading and validation.

``Settings.from_env()`` is called with a controlled environment; no real
credentials are ever used and the module-level ``settings`` object is left
untouched.
"""

import pytest

from app.config import ConfigurationError, Settings

# Environment variables that _get_float / _env read, reset between tests.
ENV_VARS = {
    "APP_NAME",
    "APP_ENV",
    "DEBUG",
    "HTTP_TIMEOUT_SECONDS",
    "PLATFORM_TIMEOUT_SECONDS",
    "DEVTO_API_KEY",
    "MASTODON_INSTANCE_URL",
    "MASTODON_ACCESS_TOKEN",
    "BLUESKY_HANDLE",
    "BLUESKY_APP_PASSWORD",
    "BLUESKY_SERVICE_URL",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
    "LINKEDIN_ACCESS_TOKEN",
    "LINKEDIN_AUTHOR_URN",
    "LINKEDIN_API_VERSION",
}


def _set_env(monkeypatch, env):
    """Set ``env`` (None removes the variable) without loading settings."""
    for key in ENV_VARS:
        monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        if value is None:
            monkeypatch.delenv(key, raising=False)
        else:
            monkeypatch.setenv(key, value)


def _settings(monkeypatch, env):
    _set_env(monkeypatch, env)
    return Settings.from_env()


def test_default_timeouts_when_env_unset(monkeypatch):
    settings = _settings(monkeypatch, {})
    assert settings.http_timeout_seconds == 15.0
    assert settings.platform_timeout_seconds == 30.0


def test_linkedin_api_version_defaults_to_current_verified_release():
    assert Settings().linkedin_api_version == "202611"


def test_valid_timeout_values_are_loaded_and_trimmed(monkeypatch):
    settings = _settings(
        monkeypatch,
        {"HTTP_TIMEOUT_SECONDS": " 10.5 ", "PLATFORM_TIMEOUT_SECONDS": "60"},
    )
    assert settings.http_timeout_seconds == 10.5
    assert settings.platform_timeout_seconds == 60.0


def test_whitespace_timeout_is_treated_as_unset(monkeypatch):
    settings = _settings(monkeypatch, {"HTTP_TIMEOUT_SECONDS": "   "})
    assert settings.http_timeout_seconds == 15.0


@pytest.mark.parametrize("bad_value", ["not-a-number", "10s", "inf", "nan"])
def test_invalid_timeout_value_raises_clear_error(monkeypatch, bad_value):
    _set_env(monkeypatch, {"HTTP_TIMEOUT_SECONDS": bad_value})
    with pytest.raises(ConfigurationError) as exc_info:
        Settings.from_env()
    error = str(exc_info.value)
    assert "HTTP_TIMEOUT_SECONDS" in error
    assert "number of seconds" in error
    assert bad_value in error


def test_negative_timeout_is_rejected(monkeypatch):
    _set_env(monkeypatch, {"HTTP_TIMEOUT_SECONDS": "-5"})
    with pytest.raises(ConfigurationError) as exc_info:
        Settings.from_env()
    assert "HTTP_TIMEOUT_SECONDS" in str(exc_info.value)
    assert "positive" in str(exc_info.value)


def test_zero_timeout_is_rejected(monkeypatch):
    _set_env(monkeypatch, {"PLATFORM_TIMEOUT_SECONDS": "0"})
    with pytest.raises(ConfigurationError) as exc_info:
        Settings.from_env()
    assert "PLATFORM_TIMEOUT_SECONDS" in str(exc_info.value)


def test_configuration_error_message_never_leaks_credentials(monkeypatch):
    _set_env(
        monkeypatch,
        {
            "DEVTO_API_KEY": "sk-devto-secret-12345",
            "HTTP_TIMEOUT_SECONDS": "broken",
        },
    )
    with pytest.raises(ConfigurationError) as exc_info:
        Settings.from_env()
    assert "sk-devto-secret-12345" not in str(exc_info.value)


def test_platform_credentials_are_optional(monkeypatch):
    """An empty configuration loads fine; platforms are simply unconfigured."""
    settings = _settings(monkeypatch, {})
    assert settings.devto_api_key == ""
    assert settings.telegram_bot_token == ""
    assert settings.linkedin_access_token == ""

    from app.platforms import build_platforms

    platforms = build_platforms(settings)
    assert len(platforms) == 5
    for platform in platforms:
        assert platform.missing_credentials()  # every platform reports missing ones


def test_from_env_loads_all_credential_variables(monkeypatch):
    env = {
        "DEVTO_API_KEY": "devto-key",
        "MASTODON_INSTANCE_URL": "https://mastodon.example",
        "MASTODON_ACCESS_TOKEN": "mastodon-token",
        "BLUESKY_HANDLE": "me.bsky.social",
        "BLUESKY_APP_PASSWORD": "app-password",
        "TELEGRAM_BOT_TOKEN": "123456:bot-token",
        "TELEGRAM_CHAT_ID": "@mychannel",
        "LINKEDIN_ACCESS_TOKEN": "linkedin-token",
        "LINKEDIN_AUTHOR_URN": "urn:li:person:abc123",
    }
    settings = _settings(monkeypatch, env)
    assert settings.devto_api_key == "devto-key"
    assert settings.mastodon_instance_url == "https://mastodon.example"
    assert settings.bluesky_handle == "me.bsky.social"
    assert settings.telegram_chat_id == "@mychannel"
    assert settings.linkedin_author_urn == "urn:li:person:abc123"