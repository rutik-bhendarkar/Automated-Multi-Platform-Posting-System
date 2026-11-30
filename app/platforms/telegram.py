"""Telegram (Bot API) integration."""

import re
from typing import Optional
from urllib.parse import quote

import httpx

from app.platforms.base import BasePlatform, PlatformAuthError, PlatformError, PostOutcome


class TelegramPlatform(BasePlatform):
    """Publishes a message to a Telegram chat through the Bot API."""

    name = "Telegram"
    API_BASE = "https://api.telegram.org"

    @property
    def credentials(self) -> dict[str, str]:
        return {
            "TELEGRAM_BOT_TOKEN": self._settings.telegram_bot_token,
            "TELEGRAM_CHAT_ID": self._settings.telegram_chat_id,
        }

    async def _publish(self, message: str, client: httpx.AsyncClient) -> PostOutcome:
        configured_chat = self._settings.telegram_chat_id
        if not isinstance(configured_chat, str):
            raise PlatformError("Invalid TELEGRAM_CHAT_ID configuration.")
        chat_target = configured_chat.strip()
        is_username = re.fullmatch(r"@[A-Za-z0-9_]{5,32}", chat_target) is not None
        digits = chat_target[1:] if chat_target.startswith("-") else chat_target
        is_numeric_id = (
            re.fullmatch(r"-?\d+", chat_target) is not None
            and digits.strip("0") != ""
        )
        if not is_username and not is_numeric_id:
            raise PlatformError(
                "Invalid TELEGRAM_CHAT_ID; expected a chat ID or public @username."
            )
        url = f"{self.API_BASE}/bot{self._settings.telegram_bot_token}/sendMessage"
        response = await client.post(
            url,
            json={"chat_id": chat_target, "text": message},
        )

        if response.status_code == 429:
            raise self._rate_limit_error(response)
        self._check_response(response)

        data = self._json(response)
        if data.get("ok") is not True:
            error_code = data.get("error_code")
            if error_code == 401:
                raise PlatformAuthError("Authentication failed (HTTP 401).")
            if error_code == 403:
                raise PlatformAuthError("Access forbidden (HTTP 403).")
            if error_code == 429:
                raise self._rate_limit_error(response)
            detail = data.get("description")
            if not isinstance(detail, str) or not detail.strip():
                detail = "request was rejected"
            raise PlatformError(f"Telegram API error: {detail}")

        result = data.get("result")
        if not isinstance(result, dict):
            raise PlatformError("Telegram returned an invalid message result.")
        message_id = result.get("message_id")
        if (
            not isinstance(message_id, int)
            or isinstance(message_id, bool)
            or message_id <= 0
        ):
            raise PlatformError("Unexpected response: Telegram did not return a message ID.")

        chat = result.get("chat")
        if not isinstance(chat, dict):
            raise PlatformError("Telegram returned an invalid chat in the message result.")
        chat_id = chat.get("id")
        chat_type = chat.get("type")
        if (
            not isinstance(chat_id, int)
            or isinstance(chat_id, bool)
            or chat_id == 0
            or not isinstance(chat_type, str)
            or chat_type not in {"private", "group", "supergroup", "channel"}
        ):
            raise PlatformError("Telegram returned an incomplete chat in the message result.")

        username = chat.get("username")
        if isinstance(username, str) and re.fullmatch(r"[A-Za-z0-9_]{5,32}", username):
            safe_username = quote(username, safe="_")
            return PostOutcome(
                posted_url=f"https://t.me/{safe_username}/{message_id}",
                public_access=True,
            )
        return PostOutcome(posted_url=None, public_access=False)

    @staticmethod
    def _rate_limit_error(response: httpx.Response) -> PlatformError:
        """Include a validated retry delay when Telegram provides one."""
        retry_after: Optional[int] = None
        header_value = response.headers.get("Retry-After", "")
        if header_value.isdecimal():
            retry_after = int(header_value)
        else:
            try:
                data = response.json()
            except ValueError:
                data = {}
            parameters = data.get("parameters") if isinstance(data, dict) else None
            value = parameters.get("retry_after") if isinstance(parameters, dict) else None
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                retry_after = value
        message = "Rate limit exceeded (HTTP 429)."
        if retry_after is not None:
            message += f" Retry after {retry_after} seconds."
        return PlatformError(message)
