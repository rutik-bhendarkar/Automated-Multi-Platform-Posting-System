"""Base class shared by every platform integration."""

from __future__ import annotations

import asyncio
import datetime as dt
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional

import httpx

from app.config import Settings
from app.schemas.response import PlatformResult

logger = logging.getLogger(__name__)

# Telegram puts the bot token inside the request URL, and httpx logs request
# URLs at INFO level. Keep these loggers quiet so secrets never reach the logs.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

ERROR_MISSING_CREDENTIALS = "Platform credentials are not configured."
MAX_ERROR_LENGTH = 300


class PlatformError(Exception):
    """A platform rejected the request or returned an unusable response."""


class PlatformAuthError(PlatformError):
    """Authentication or authorization failed (HTTP 401 / 403)."""


@dataclass(frozen=True)
class PostOutcome:
    """What a successful publish returns to the base class."""

    posted_url: Optional[str]
    public_access: bool


class BasePlatform(ABC):
    """Template for a platform integration.

    Subclasses only describe *how to publish* (``_publish``) and *which
    credentials they need* (``credentials``). The public ``post_message`` method
    handles everything else in one place: missing credentials, HTTP errors,
    network errors, an overall time limit, secret redaction and building the
    standard ``PlatformResult``.

    A result is only ``success`` when the platform answered with a 2xx response
    that contains the expected confirmation (e.g. the post URL or ID). Anything
    else is ``failed``.
    """

    name: str = "Unnamed platform"

    def __init__(
        self,
        settings: Settings,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        self._settings = settings
        self._transport = transport  # tests inject httpx.MockTransport here

    # ----- To be implemented by every platform -----

    @property
    @abstractmethod
    def credentials(self) -> Dict[str, str]:
        """Required settings as ``{ENV_VARIABLE_NAME: value}``."""

    @abstractmethod
    async def _publish(self, message: str, client: httpx.AsyncClient) -> PostOutcome:
        """Publish the message. Raise ``PlatformError`` on any failure."""

    # ----- Configuration status (used by GET /platforms) -----

    @property
    def configured(self) -> bool:
        """True when all required credentials are present (non-empty)."""
        return all(bool(value) for value in self.credentials.values())

    def status(self) -> str:
        """Return a human-readable configuration status for this platform.

        This only reflects local configuration, not live API availability.
        """
        if not self.configured:
            return "missing_credentials"
        return "ready"

    # ----- Public API -----

    def missing_credentials(self) -> List[str]:
        """Names of required environment variables that are empty."""
        return [name for name, value in self.credentials.items() if not value]

    async def post_message(self, message: str) -> PlatformResult:
        """Publish ``message`` and always return a ``PlatformResult`` (never raises)."""
        missing = self.missing_credentials()
        if missing:
            return self._failure(
                f"{ERROR_MISSING_CREDENTIALS} Missing: {', '.join(missing)}.",
                uncertain=False,
            )

        try:
            outcome = await asyncio.wait_for(
                self._attempt(message),
                timeout=self._settings.platform_timeout_seconds,
            )
        except PlatformError as exc:
            # 401/403/429/409/422 and other API errors are definite rejections:
            # the platform did not accept the post.
            return self._failure(str(exc), uncertain=False)
        except (httpx.TimeoutException, asyncio.TimeoutError):
            # A timeout does not prove the request was rejected: it may have been
            # transmitted but the confirmation never came back.
            return self._failure("Request timed out.", uncertain=True)
        except httpx.RequestError as exc:
            # Only the exception class name: its message could contain a URL.
            # A network failure after transmission is uncertain.
            return self._failure(f"Network error ({type(exc).__name__}).", uncertain=True)
        except Exception as exc:  # noqa: BLE001 - one platform must never crash the API
            return self._failure(f"Unexpected error ({type(exc).__name__}).", uncertain=True)
        return self._success(outcome, uncertain=False)

    # ----- Helpers for subclasses -----

    async def _attempt(self, message: str) -> PostOutcome:
        """One publish attempt with its own HTTP client."""
        async with self._new_client() as client:
            return await self._publish(message, client)

    def _new_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=self._settings.http_timeout_seconds,
            transport=self._transport,
        )

    def _check_response(self, response: httpx.Response) -> None:
        """Raise a descriptive ``PlatformError`` unless the response is 2xx."""
        if response.is_success:
            return
        status = response.status_code
        detail = self._extract_detail(response)
        suffix = f": {detail}" if detail else "."
        if status == 401:
            raise PlatformAuthError(f"Authentication failed (HTTP 401){suffix}")
        if status == 403:
            raise PlatformAuthError(f"Access forbidden (HTTP 403){suffix}")
        if status == 429:
            retry_after = response.headers.get("Retry-After", "")
            retry_note = ""
            if retry_after.isdecimal():
                retry_note = f" Retry after {int(retry_after)} seconds."
            raise PlatformError(f"Rate limit exceeded (HTTP 429).{retry_note}")
        if status == 409:
            raise PlatformError(f"Conflict (HTTP 409){suffix}")
        if status == 422:
            raise PlatformError(f"Validation failed (HTTP 422){suffix}")
        raise PlatformError(f"API error (HTTP {status}){suffix}")

    @staticmethod
    def _require_http_url(value: object, description: str) -> str:
        """Validate an absolute HTTP(S) URL returned by a platform."""
        if not isinstance(value, str) or not value:
            raise PlatformError(f"Unexpected response: {description} URL is missing.")
        try:
            url = httpx.URL(value)
        except (TypeError, ValueError, httpx.InvalidURL):
            raise PlatformError(f"Unexpected response: {description} URL is invalid.") from None
        if (
            url.scheme not in {"http", "https"}
            or not url.host
            or url.username
            or url.password
        ):
            raise PlatformError(f"Unexpected response: {description} URL is invalid.")
        return str(url)

    @staticmethod
    def _json(response: httpx.Response) -> dict:
        """Parse a JSON object response or raise ``PlatformError``."""
        try:
            data = response.json()
        except ValueError:
            raise PlatformError("Platform returned an invalid (non-JSON) response.") from None
        if not isinstance(data, dict):
            raise PlatformError("Platform returned an unexpected response format.")
        return data

    @staticmethod
    def _extract_detail(response: httpx.Response) -> str:
        """Best-effort human-readable error detail from an error response."""
        try:
            data = response.json()
        except ValueError:
            return ""
        if isinstance(data, dict):
            for key in ("description", "message", "error_description", "error", "errors"):
                value = data.get(key)
                if value:
                    return str(value)[:200]
        return ""

    # ----- Result builders -----

    def _success(self, outcome: PostOutcome, *, uncertain: bool = False) -> PlatformResult:
        logger.info("[%s] posted successfully", self.name)
        now = dt.datetime.now(dt.timezone.utc)
        return PlatformResult(
            platform=self.name,
            status="success",
            posted_url=outcome.posted_url,
            public_access=outcome.public_access,
            date=now.date(),
            time=now.time().replace(microsecond=0),
            error=None,
            uncertain=uncertain,
        )

    def _failure(self, error: str, *, uncertain: bool = False) -> PlatformResult:
        safe_error = self._redact(error)[:MAX_ERROR_LENGTH]
        logger.warning("[%s] posting failed: %s", self.name, safe_error)
        return PlatformResult(
            platform=self.name,
            status="failed",
            posted_url=None,
            public_access=False,
            date=None,
            time=None,
            error=safe_error,
            uncertain=uncertain,
        )

    def _redact(self, text: str) -> str:
        """Replace any configured credential value found in ``text``."""
        for value in self.credentials.values():
            if value:
                text = text.replace(value, "***")
        return text
