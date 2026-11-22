"""Reusable validation logic for the posting message."""

import re
from typing import List
from urllib.parse import urlparse

MAX_MESSAGE_LENGTH = 200
ALLOWED_SCHEMES = {"http", "https"}

# Error messages (kept in one place so tests and API stay consistent).
ERROR_EMPTY = "Message cannot be empty."
ERROR_TOO_LONG = f"Message must not exceed {MAX_MESSAGE_LENGTH} characters."
ERROR_URL_COUNT = "Message must contain exactly one URL."
ERROR_INVALID_URL = "Message contains an invalid URL."

# Punctuation that may stick to a URL at the end/start of a word in a sentence.
_TRAILING_PUNCTUATION = ".,;:!?)]}>\"'"
_LEADING_PUNCTUATION = "([{<\"'"

# Closing brackets that may legitimately end a URL (for example a Wikipedia
# disambiguation path like .../Python_(programming_language)). A trailing
# closing bracket is only stripped when it is *not* balanced by an opening
# bracket earlier in the same candidate, so sentence punctuation like
# "https://example.com.)" is cleaned while balanced URL brackets are kept.
_CLOSING_TO_OPENING = {")": "(", "]": "[", "}": "{", ">": "<"}

# A word "looks like" a domain/link when it is e.g. example.com or example.com/path.
_DOMAIN_LIKE = re.compile(r"^[\w-]+(\.[\w-]+)*\.[a-zA-Z]{2,}(?::\d+)?([/?#]\S*)?$")
# A single DNS label (letters, digits, hyphens; no leading/trailing hyphen).
_HOST_LABEL = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$", re.IGNORECASE)


def _strip_trailing_punctuation(word: str) -> str:
    """Strip sentence punctuation from the end of ``word``.

    ``.,;:!?`` are always stripped. A closing bracket (``)]}>``) is stripped
    only when it has no matching opening bracket earlier in the candidate, so
    that URLs like ``.../Python_(programming_language)`` are kept intact while
    ``https://example.com.)`` becomes ``https://example.com``.
    """
    while word and word[-1] in _TRAILING_PUNCTUATION:
        char = word[-1]
        if char in _CLOSING_TO_OPENING:
            opening = _CLOSING_TO_OPENING[char]
            if word.count(opening) >= word.count(char):
                # The closing bracket is balanced by an opening one: keep it.
                break
        word = word[:-1]
    return word


def _clean_word(word: str) -> str:
    """Strip sentence punctuation around a word."""
    return _strip_trailing_punctuation(word.strip(_LEADING_PUNCTUATION))


def extract_url_candidates(message: str) -> List[str]:
    """Return every word in the message that looks like a URL or link.

    A word is a candidate if it contains a scheme (``xxx://``), starts with
    ``www.``, or looks like a domain name (``example.com``). Candidates are
    checked for validity separately, so ``example.com`` is detected and then
    rejected as an invalid (scheme-less) URL.
    """
    candidates = []
    for word in message.split():
        cleaned = _clean_word(word)
        if not cleaned:
            continue
        lowered = cleaned.lower()
        if "://" in lowered or lowered.startswith("www.") or _DOMAIN_LIKE.match(cleaned):
            candidates.append(cleaned)
    return candidates


def is_valid_url(url: str) -> bool:
    """Check that a URL is a well-formed absolute HTTP/HTTPS URL."""
    if any(ch.isspace() for ch in url):
        return False
    try:
        parsed = urlparse(url)
        _ = parsed.port  # raises ValueError for an invalid port
    except ValueError:
        return False

    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        return False

    host = parsed.hostname
    if not host:
        return False

    labels = host.split(".")
    if len(labels) < 2:  # e.g. "https://localhost" or "https://not-a-valid-url"
        return False
    if not all(_HOST_LABEL.match(label) for label in labels):
        return False

    tld = labels[-1]
    return tld.lower().startswith("xn--") or (tld.isalpha() and len(tld) >= 2)


def validate_message(message: str) -> str:
    """Validate the message and return it trimmed.

    Raises:
        ValueError: with a clear, user-facing message when a rule is broken.
    """
    cleaned = message.strip()

    if not cleaned:
        raise ValueError(ERROR_EMPTY)

    if len(cleaned) > MAX_MESSAGE_LENGTH:
        raise ValueError(ERROR_TOO_LONG)

    urls = extract_url_candidates(cleaned)
    if len(urls) != 1:
        raise ValueError(ERROR_URL_COUNT)

    if not is_valid_url(urls[0]):
        raise ValueError(ERROR_INVALID_URL)

    return cleaned
