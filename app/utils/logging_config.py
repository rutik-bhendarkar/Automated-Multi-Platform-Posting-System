"""Application logging setup."""

import logging

_LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"


def configure_logging(debug: bool = False) -> None:
    """Send the application's logs (logger ``app``) to the console.

    The log messages never contain credentials: platform errors are redacted
    before they are logged, and httpx request logging (whose URLs can contain a
    Telegram bot token) is kept at WARNING level.
    """
    app_logger = logging.getLogger("app")
    app_logger.setLevel(logging.DEBUG if debug else logging.INFO)
    if not app_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(_LOG_FORMAT))
        app_logger.addHandler(handler)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
