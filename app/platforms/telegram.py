"""Telegram (Bot API) integration."""

import httpx

from app.platforms.base import BasePlatform, PlatformAuthError, PlatformError, PostOutcome


class TelegramPlatform(BasePlatform):
    """Publishes the message to a Telegram channel through a bot.

    Docs: https://core.telegram.org/bots/api#sendmessage
    Auth: bot token from @BotFather; the bot must be an administrator of the
          channel with permission to post messages.
    URL: Only public channels (with a @username) have a public t.me link.
         Private chats/groups are reported as not publicly accessible.
    Security: the bot token appears in the request URL
              (https://api.telegram.org/bot{token}/sendMessage). httpx request
              logging is kept at WARNING level to avoid leaking the token.
    """

    name = "Telegram"
    API_BASE = "https://api.telegram.org"

    @property
    def credentials(self):
        return {
            "TELEGRAM_BOT_TOKEN": self._settings.telegram_bot_token,
            "TELEGRAM_CHAT_ID": self._settings.telegram_chat_id,
        }

    async def _publish(self, message: str, client: httpx.AsyncClient) -> PostOutcome:
        url = f"{self.API_BASE}/bot{self._settings.telegram_bot_token}/sendMessage"
        response = await client.post(
            url,
            json={"chat_id": self._settings.telegram_chat_id, "text": message},
        )

        # Telegram returns HTTP 200 even for API-level errors; check the body.
        if response.status_code == 401:
            raise PlatformAuthError(
                "Authentication failed (HTTP 401): invalid Telegram bot token."
            )
        if response.status_code == 403:
            raise PlatformAuthError(
                "Access forbidden (HTTP 403): bot is not authorized to post to this chat."
            )
        if response.status_code == 429:
            raise PlatformError("Rate limit exceeded (HTTP 429): Telegram rate limit reached.")

        self._check_response(response)

        data = self._json(response)
        if not data.get("ok"):
            raise PlatformError(f"Telegram error: {data.get('description', 'unknown error')}")

        result = data.get("result") or {}
        message_id = result.get("message_id")
        if not message_id:
            raise PlatformError("Unexpected response: Telegram did not return a message ID.")

        chat = result.get("chat") or {}
        username = chat.get("username")
        chat_type = chat.get("type")

        # Only public channels (with a @username) have a public t.me link.
        if username:
            return PostOutcome(posted_url=f"https://t.me/{username}/{message_id}", public_access=True)

        # Private chats, groups, or channels without a username are not public.
        return PostOutcome(
            posted_url=None,
            public_access=False,
        )
