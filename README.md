# Automated Multi-Platform Posting System

## Project Description

A FastAPI application that accepts one short message containing a call-to-action
(CTA) link and publishes it to several third-party platforms through their
**official APIs**. Every platform is processed independently: one platform's
failure never stops the others, and the response reports the outcome of each one.

Platform selection is handled internally. API clients only send the message.

> **Important:** the application only reports `success` for a platform when that
> platform's API returned a successful response that confirms the post. Without
> valid credentials and the required permissions a platform is reported as
> `failed`. See [Limitations](#limitations).

## Features

- FastAPI REST API with automatic Swagger documentation
- Message validation
  - Maximum 200 characters
  - Exactly one valid CTA URL (HTTP or HTTPS)
- Multi-platform architecture (5 platforms) built on one reusable base class
- Independent, concurrent platform processing
- Failure isolation: errors are reported only for the affected platform
- Credentials come from environment variables only
- Structured, consistent results for every platform
- Secrets are redacted from errors and never logged
- Automated tests (190) that never call a real API

## Technology Stack

- Python 3.9+
- FastAPI
- Uvicorn
- Pydantic v2
- HTTPX (async HTTP client)
- python-dotenv
- pytest

## Project Structure

```text
automated-multi-platform-posting/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app and routes
│   ├── config.py                  # Settings loaded from environment variables
│   ├── schemas/
│   │   ├── request.py             # PostingRequest (validated message)
│   │   └── response.py            # PlatformResult, PostingResponse, error models
│   ├── validators/
│   │   └── message_validator.py   # Length and URL validation rules
│   ├── platforms/
│   │   ├── base.py                # BasePlatform: shared logic and error handling
│   │   ├── devto.py               # DEV Community
│   │   ├── mastodon.py            # Mastodon
│   │   ├── bluesky.py             # Bluesky
│   │   ├── telegram.py            # Telegram
│   │   └── linkedin.py            # LinkedIn
│   ├── services/
│   │   └── posting_service.py     # Runs all platforms independently
│   └── utils/
│       ├── exception_handlers.py  # Clean 422 / 500 error bodies
│       ├── logging_config.py      # Console logging setup
│       └── text.py                # Small text helpers
├── tests/
│   ├── conftest.py                # Blocks real platforms in API tests
│   ├── fakes.py                   # Fake platforms and mocked HTTP responses
│   ├── test_validation.py
│   ├── test_posting_service.py
│   ├── test_platforms.py
│   ├── test_api.py
│   └── test_integration.py
├── docs/
│   └── sample-output.md           # Captured test run, API calls and logs
├── .env.example
├── .gitignore
├── pytest.ini
├── requirements.txt
├── README.md
└── run.py
```

## Installation

Windows PowerShell, from the project folder:

```powershell
# 1. Create a virtual environment
python -m venv .venv

# 2. Activate it
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt
```

If activation is blocked, run this once and activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

## Environment Setup

```powershell
Copy-Item .env.example .env
```

Open `.env` and add the credentials for the platforms you want to use. A
platform whose variables are left empty is reported as `failed` with the error
`Platform credentials are not configured.` and is never contacted.

**Never commit `.env` to GitHub.** It is listed in `.gitignore`.

| Variable | Purpose |
|---|---|
| `APP_NAME`, `APP_ENV` | Application name and environment |
| `DEBUG` | `true` makes logs more verbose. It never exposes error details. |
| `HTTP_TIMEOUT_SECONDS` | Timeout of each HTTP request (default 15) |
| `PLATFORM_TIMEOUT_SECONDS` | Overall deadline per platform (default 30) |

Timeout values must be positive numbers. An invalid value (for example
`HTTP_TIMEOUT_SECONDS=abc` or `PLATFORM_TIMEOUT_SECONDS=0`) makes the
application refuse to start with a clear error message instead of silently
falling back to a default.

Platform variables are listed in [Supported Platforms](#supported-platforms).

## Running the Application

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 4000 --reload
```

Alternative: `python run.py` (same host and port).

## Swagger API Documentation

Open http://localhost:4000/docs after starting the server.

## API Documentation

### GET /health

```json
{"status": "healthy", "service": "Automated Multi-Platform Posting System"}
```

### POST /posting

Validates the message, then posts it to every platform.

Request:

```json
{
  "message": "Check out our latest business platform and grow your online visibility. https://example.com"
}
```

Only `message` is accepted. Any other field, such as `platform`, is rejected.

Response fields:

| Field | Meaning |
|---|---|
| `success` | `true` if **at least one** platform posted successfully, otherwise `false` |
| `message` | Overall outcome (see below) |
| `results` | One entry per platform |

`message` is one of: `All platforms processed successfully.`,
`Posting completed with partial failures.` or `All platform posting attempts failed.`

Each entry in `results` has the same fields:

| Field | Meaning |
|---|---|
| `platform` | Platform name |
| `status` | `success` or `failed` |
| `posted_url` | URL of the published post, or `null` |
| `public_access` | Whether the platform's response indicates the post is public |
| `date`, `time` | When it was posted (UTC), or `null` on failure |
| `error` | Error description, or `null` on success |

HTTP status codes: `200` when the request was valid (even if platforms failed,
check `success` and `results`), `422` for invalid input, `500` for an
unexpected internal error.

## Validation Rules

- The message cannot be empty or contain only whitespace.
- Maximum 200 characters (counted after trimming surrounding whitespace).
- Exactly one URL: no URL, or two or more URLs, is rejected.
- The URL must be a valid absolute `http://` or `https://` URL with a proper
  domain (for example `https://example.com`).
- `example.com`, `www.example.com`, `ftp://example.com` and `https://localhost`
  are rejected as invalid URLs.
- No other fields are accepted. Platform selection is internal.
- The request body must be valid JSON.

## Supported Platforms

All five integrations use official, documented APIs. None of them posts until
you provide valid credentials, and some need a developer app or special
permissions. They have been tested with mocked HTTP responses only; they have
not been run against the live services in this repository.

| Platform | Purpose | Authentication | Environment variables | Official documentation |
|---|---|---|---|---|
| DEV Community | Publishes a short public article | `api-key` header | `DEVTO_API_KEY` | https://developers.forem.com/api/v1 |
| Mastodon | Publishes a public status | OAuth 2.0 bearer token with scope `write:statuses` | `MASTODON_INSTANCE_URL`, `MASTODON_ACCESS_TOKEN` | https://docs.joinmastodon.org/methods/statuses/ |
| Bluesky | Publishes a public post | Handle and app password, exchanged for a session token | `BLUESKY_HANDLE`, `BLUESKY_APP_PASSWORD`, `BLUESKY_SERVICE_URL` (optional) | https://docs.bsky.app/docs/get-started |
| Telegram | Sends a message to a channel | Bot token | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | https://core.telegram.org/bots/api#sendmessage |
| LinkedIn | Publishes a public member post | OAuth 2.0 member token with permission `w_member_social` | `LINKEDIN_ACCESS_TOKEN`, `LINKEDIN_AUTHOR_URN`, `LINKEDIN_API_VERSION` (optional) | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api |

Important limitations:

- **DEV Community:** DEV is article-based, so the message becomes a short article
  (the title is derived from the message). DEV may moderate new accounts or
  reject duplicate articles.
- **Mastodon:** you need an account on an instance and an access token created
  in that instance's developer settings.
- **Bluesky:** use an app password, never your main password.
- **Telegram:** the bot must be an administrator of the channel with permission
  to post. A public link is only available for public channels.
- **LinkedIn:** requires a LinkedIn developer app with the "Share on LinkedIn"
  product and an OAuth token from the 3-legged flow. Tokens expire. The OAuth
  login flow is not implemented here.

## Example Responses

The values below are illustrative examples, not real posts.

**Successful result** (all platforms succeeded; one entry shown):

```json
{
  "success": true,
  "message": "All platforms processed successfully.",
  "results": [
    {
      "platform": "Mastodon",
      "status": "success",
      "posted_url": "https://mastodon.example/@user/123456789",
      "public_access": true,
      "date": "2026-11-15",
      "time": "18:00:00",
      "error": null
    }
  ]
}
```

**Partial failure result** (one entry of each kind shown):

```json
{
  "success": true,
  "message": "Posting completed with partial failures.",
  "results": [
    {
      "platform": "Bluesky",
      "status": "success",
      "posted_url": "https://bsky.app/profile/user.bsky.social/post/3kabc123",
      "public_access": true,
      "date": "2026-11-15",
      "time": "18:00:01",
      "error": null
    },
    {
      "platform": "DEV Community",
      "status": "failed",
      "posted_url": null,
      "public_access": false,
      "date": null,
      "time": null,
      "error": "Authentication failed (HTTP 401): unauthorized"
    },
    {
      "platform": "Telegram",
      "status": "failed",
      "posted_url": null,
      "public_access": false,
      "date": null,
      "time": null,
      "error": "Platform credentials are not configured. Missing: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID."
    }
  ]
}
```

**Validation error result** (HTTP 422):

```json
{
  "success": false,
  "error": "Validation failed",
  "details": [
    {"field": "message", "message": "Message must contain exactly one URL."}
  ]
}
```

Real captured output is in [docs/sample-output.md](docs/sample-output.md).

## Running Tests

```powershell
pytest -v
```

The tests never make real API calls. Platform HTTP traffic is answered by
`httpx.MockTransport`, and API tests replace the posting service with fakes.
No real credentials are needed.

## Security

- No API keys, tokens or passwords are committed. The tests use obviously fake values.
- `.env` is ignored by Git; `.env.example` contains placeholders only.
- All credentials are read from environment variables.
- Credentials are redacted from platform error messages, are never returned in
  API responses and are not logged.
- Unexpected errors return a generic `500` response without internal details.
- Only official platform APIs are used. There is no web scraping and no
  bypassing of authentication or platform restrictions.

## Limitations

- **Credentials are required.** Without them a platform is reported as `failed`;
  nothing is posted and no request is sent to it.
- **Developer access:** LinkedIn needs a developer app, the "Share on LinkedIn"
  product and an OAuth token that expires. Telegram needs a channel where the bot is an admin.
  Other platforms may change their access rules, free tiers or approval
  requirements at any time.
- **OAuth flows are not implemented.** You must obtain tokens yourself and put them in `.env`.
- **Not verified against live services.** The integrations follow the official
  documentation and are tested with mocked responses. Run them with your own
  credentials to confirm they work for your accounts.
- **`public_access`** is derived from the platform's response (for example the
  returned visibility, or whether a public channel link exists). The application
  does not fetch the post's URL to confirm it is reachable.
- **Platform rules still apply:** moderation, duplicate-content checks and rate
  limits can reject a post. These are reported as `failed` with the platform's error.
- The message is posted as-is to each platform. Platform-specific formatting is
  minimal (clickable link on Bluesky, text escaping on LinkedIn).
- There is no retry logic: a failed platform is reported once.
