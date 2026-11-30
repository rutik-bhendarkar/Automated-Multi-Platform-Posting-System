"""Application logging setup.

Logs are structured (JSON) so they can be consumed by log aggregators. Each
record includes the request ID, caller identifier and idempotency key (when
available) from the request context.

Credential values are never logged: platform errors are redacted before they
reach the logger, httpx/httpcore request logging (whose URLs can contain a
Telegram bot token) is kept at WARNING level, and authentication headers are
never recorded.
"""

import json
import logging
from typing import Any, Dict

from app.middleware.request_id import (
    caller_id_var,
    idempotency_key_var,
    request_id_var,
)


class StructuredFormatter(logging.Formatter):
    """Emit one JSON object per log record with stable request context."""

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "ts": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_var.get("-"),
            "caller_id": caller_id_var.get("-"),
            "idempotency_key": idempotency_key_var.get("-"),
            "msg": record.getMessage(),
        }
        if record.exc_info:
            # Record only the exception class, never its payload (which could
            # contain credentials or URLs).
            payload["error"] = type(record.exc_info[1]).__name__
        return json.dumps(payload)


def configure_logging(debug: bool = False) -> None:
    """Send the application's logs (logger ``app``) to the console as JSON."""
    app_logger = logging.getLogger("app")
    app_logger.setLevel(logging.DEBUG if debug else logging.INFO)
    if not app_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(StructuredFormatter())
        app_logger.addHandler(handler)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
