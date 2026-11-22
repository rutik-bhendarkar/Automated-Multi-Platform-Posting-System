"""Application configuration loaded from environment variables."""

import math
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


class ConfigurationError(ValueError):
    """Raised when the environment configuration is invalid.

    The message is safe to show to an operator: it never contains credential
    values.
    """

# Load variables from the .env file located in the project root (if present).
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _env(name: str, default: str = "") -> str:
    """Read a string environment variable (trimmed). Empty values use the default."""
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip()


def _get_bool(name: str, default: bool = False) -> bool:
    """Read an environment variable and interpret it as a boolean."""
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_float(name: str, default: float) -> float:
    """Read an environment variable as a positive float.

    An absent or empty value yields the default. A present value that is not a
    number, or is not strictly positive, raises :class:`ConfigurationError` with
    a clear message instead of silently falling back to the default.
    """
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw.strip())
    except ValueError:
        raise ConfigurationError(
            f"Invalid {name}={raw.strip()!r}: must be a number of seconds "
            f"(for example 15)."
        )
    if not math.isfinite(value):
        raise ConfigurationError(
            f"Invalid {name}={raw.strip()!r}: must be a finite number of seconds."
        )
    if value <= 0:
        raise ConfigurationError(
            f"Invalid {name}={value}: must be a positive number of seconds."
        )
    return value


@dataclass(frozen=True)
class Settings:
    """Central place for all application settings.

    Field defaults are static (no environment access), so ``Settings()`` is an
    "empty" configuration. This keeps tests independent from a developer's real
    ``.env`` file. Use :meth:`from_env` to load the real configuration.
    """

    # --- Application ---
    app_name: str = "Automated Multi-Platform Posting System"
    app_env: str = "development"
    debug: bool = False
    http_timeout_seconds: float = 15.0      # per HTTP operation (connect/read/...)
    platform_timeout_seconds: float = 30.0  # overall deadline for one platform

    # --- DEV Community (Forem API) ---
    devto_api_key: str = ""

    # --- Mastodon ---
    mastodon_instance_url: str = ""
    mastodon_access_token: str = ""
    mastodon_visibility: str = "public"

    # --- Bluesky (AT Protocol) ---
    bluesky_handle: str = ""
    bluesky_app_password: str = ""
    bluesky_service_url: str = "https://bsky.social"

    # --- Telegram (Bot API) ---
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    # --- LinkedIn (Posts API) ---
    linkedin_access_token: str = ""
    linkedin_author_urn: str = ""
    linkedin_api_version: str = "202607"

    @classmethod
    def from_env(cls) -> "Settings":
        """Build the settings from environment variables (and the .env file)."""
        return cls(
            app_name=_env("APP_NAME", cls.app_name),
            app_env=_env("APP_ENV", cls.app_env),
            debug=_get_bool("DEBUG", default=False),
            http_timeout_seconds=_get_float("HTTP_TIMEOUT_SECONDS", cls.http_timeout_seconds),
            platform_timeout_seconds=_get_float(
                "PLATFORM_TIMEOUT_SECONDS", cls.platform_timeout_seconds
            ),
            devto_api_key=_env("DEVTO_API_KEY"),
            mastodon_instance_url=_env("MASTODON_INSTANCE_URL"),
            mastodon_access_token=_env("MASTODON_ACCESS_TOKEN"),
            mastodon_visibility=_env("MASTODON_VISIBILITY", cls.mastodon_visibility),
            bluesky_handle=_env("BLUESKY_HANDLE"),
            bluesky_app_password=_env("BLUESKY_APP_PASSWORD"),
            bluesky_service_url=_env("BLUESKY_SERVICE_URL", cls.bluesky_service_url),
            telegram_bot_token=_env("TELEGRAM_BOT_TOKEN"),
            telegram_chat_id=_env("TELEGRAM_CHAT_ID"),
            linkedin_access_token=_env("LINKEDIN_ACCESS_TOKEN"),
            linkedin_author_urn=_env("LINKEDIN_AUTHOR_URN"),
            linkedin_api_version=_env("LINKEDIN_API_VERSION", cls.linkedin_api_version),
        )


settings = Settings.from_env()
