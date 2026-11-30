"""Application configuration loaded from environment variables.

All secrets are read from environment variables only. The settings object never
contains insecure defaults for credentials, and configuration errors never leak
credential values.
"""

import math
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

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


def _get_int(name: str, default: int) -> int:
    """Read an environment variable as a non-negative integer."""
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
    except ValueError:
        raise ConfigurationError(
            f"Invalid {name}={raw.strip()!r}: must be an integer."
        )
    if value < 0:
        raise ConfigurationError(
            f"Invalid {name}={value}: must be a non-negative integer."
        )
    return value


def _parse_cors_origins(raw: str) -> List[str]:
    """Parse a comma-separated CORS origins list into trimmed, non-empty values."""
    origins = []
    for origin in raw.split(","):
        origin = origin.strip()
        if origin:
            origins.append(origin)
    return origins


@dataclass(frozen=True)
class Settings:
    """Central place for all application settings.

    Field defaults are static (no environment access), so ``Settings()`` is an
    "empty" configuration. This keeps tests independent from a developer's real
    ``.env`` file. Use :meth:`from_env` to load the real configuration.
    """

    # --- Application ---
    app_name: str = "Automated Multi-Platform Posting System"
    environment: str = "development"          # APP_ENV / ENVIRONMENT
    debug: bool = False
    http_timeout_seconds: float = 15.0        # per HTTP operation (connect/read/...)
    platform_timeout_seconds: float = 30.0    # overall deadline for one platform

    # --- API authentication ---
    posting_api_key: str = ""                 # required to call protected endpoints

    # --- Rate limiting (requests per window per caller identity) ---
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60

    # --- CORS (empty list = no cross-origin access) ---
    cors_origins: List[str] = field(default_factory=list)

    # --- Trusted hosts (empty = accept all; set explicitly in production) ---
    trusted_hosts: List[str] = field(default_factory=list)

    # --- Persistent idempotency store (SQLite) ---
    database_url: str = "data/idempotency.sqlite"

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
    linkedin_api_version: str = "202611"

    @classmethod
    def from_env(cls) -> "Settings":
        """Build the settings from environment variables (and the .env file).

        ``ENVIRONMENT`` takes precedence over ``APP_ENV`` for the deployment
        environment; both default to ``development``.
        """
        app_env = _env("ENVIRONMENT") or _env("APP_ENV", cls.environment)
        return cls(
            app_name=_env("APP_NAME", cls.app_name),
            environment=app_env,
            debug=_get_bool("DEBUG", default=False),
            http_timeout_seconds=_get_float("HTTP_TIMEOUT_SECONDS", cls.http_timeout_seconds),
            platform_timeout_seconds=_get_float(
                "PLATFORM_TIMEOUT_SECONDS", cls.platform_timeout_seconds
            ),
            posting_api_key=_env("POSTING_API_KEY"),
            rate_limit_requests=_get_int("RATE_LIMIT_REQUESTS", cls.rate_limit_requests),
            rate_limit_window_seconds=_get_int(
                "RATE_LIMIT_WINDOW_SECONDS", cls.rate_limit_window_seconds
            ),
            cors_origins=_parse_cors_origins(_env("CORS_ORIGINS", "")),
            trusted_hosts=_parse_cors_origins(_env("TRUSTED_HOSTS", "")),
            database_url=_env("DATABASE_URL", cls.database_url),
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

    def is_production(self) -> bool:
        return self.environment.strip().lower() == "production"

    def require_auth_configured(self) -> None:
        """Fail closed when authentication is required but not configured.

        In production a missing ``POSTING_API_KEY`` prevents the service from
        starting. In other environments the service may start, but the
        authentication dependency denies every request until a key is set.
        """
        if not self.posting_api_key:
            if self.is_production():
                raise ConfigurationError(
                    "POSTING_API_KEY is required in production and must not be empty. "
                    "Set it to a secure random secret (for example in .env or the "
                    "deployment environment) and never commit it."
                )


settings = Settings.from_env()

# Never allow wildcard CORS origins together with credentials. If an operator
# configures a wildcard origin, reject it at startup instead of opening the
# application to cross-origin credential-based attacks.
_WILDCARD_ORIGIN = "*"
if _WILDCARD_ORIGIN in settings.cors_origins:
    raise ConfigurationError(
        "CORS_ORIGINS must not contain '*' when credentials are used. "
        "List explicit trusted origins (for example "
        "https://app.example.com,https://admin.example.com)."
    )
