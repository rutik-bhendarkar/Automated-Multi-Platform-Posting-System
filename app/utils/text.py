"""Small text helpers shared by the platform integrations."""

import re
from typing import Optional, Tuple
from urllib.parse import urlsplit

from app.validators.message_validator import extract_url_candidates

# Characters LinkedIn treats as markup ("little text format") in post text.
_LITTLE_TEXT_RESERVED = re.compile(r"[\\|{}@\[\]()<>#*_~]")


def find_message_url(message: str) -> Optional[Tuple[str, int, int]]:
    """Return ``(url, start, end)`` for the first URL in the message, if any."""
    candidates = extract_url_candidates(message)
    if not candidates:
        return None
    url = candidates[0]
    start = message.find(url)
    if start == -1:
        return None
    return url, start, start + len(url)


def utf8_byte_range(text: str, start: int, end: int) -> Tuple[int, int]:
    """Convert a character range of ``text`` to a UTF-8 byte range."""
    return len(text[:start].encode("utf-8")), len(text[:end].encode("utf-8"))


def build_title(message: str, max_length: int = 80) -> str:
    """Create a short title from a message (used by article-style platforms)."""
    urls = extract_url_candidates(message)
    text = message
    for url in urls:
        text = text.replace(url, "")
    text = " ".join(text.split())
    if not text:
        host = urlsplit(urls[0]).hostname if urls else None
        text = f"Explore {host}" if host else "A new article"
    if len(text) <= max_length:
        return text
    cut = text[: max_length - 3].rsplit(" ", 1)[0] or text[: max_length - 3]
    return cut.rstrip(" ,.;:-") + "..."


def escape_little_text(text: str) -> str:
    """Escape LinkedIn's reserved characters so the text is published as written."""
    return _LITTLE_TEXT_RESERVED.sub(lambda match: "\\" + match.group(0), text)
