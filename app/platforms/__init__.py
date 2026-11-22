"""Platform integrations and the registry used by the posting service."""

from typing import List, Tuple, Type

from app.config import Settings
from app.platforms.base import BasePlatform, PlatformAuthError, PlatformError, PostOutcome
from app.platforms.bluesky import BlueskyPlatform
from app.platforms.devto import DevToPlatform
from app.platforms.linkedin import LinkedInPlatform
from app.platforms.mastodon import MastodonPlatform
from app.platforms.telegram import TelegramPlatform

# To add a new platform: create a BasePlatform subclass and list it here.
PLATFORM_CLASSES: Tuple[Type[BasePlatform], ...] = (
    DevToPlatform,
    MastodonPlatform,
    BlueskyPlatform,
    TelegramPlatform,
    LinkedInPlatform,
)


def build_platforms(settings: Settings) -> List[BasePlatform]:
    """Create one instance of every registered platform."""
    return [platform_class(settings) for platform_class in PLATFORM_CLASSES]


__all__ = [
    "BasePlatform",
    "PlatformError",
    "PlatformAuthError",
    "PostOutcome",
    "DevToPlatform",
    "MastodonPlatform",
    "BlueskyPlatform",
    "TelegramPlatform",
    "LinkedInPlatform",
    "PLATFORM_CLASSES",
    "build_platforms",
]
