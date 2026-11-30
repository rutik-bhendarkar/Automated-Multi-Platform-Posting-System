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
- Automated tests that never call a real API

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

All five integrations call the providers' documented APIs. Automated tests use
mocked HTTP responses only; no live platform posting has been performed by this
project's tests.

| Platform | Purpose | Authentication | Environment variables | Official documentation |
|---|---|---|---|---|
| Platform | API workflow | Credentials and permissions | Official documentation |
|---|---|---|---|
| DEV Community | `POST https://dev.to/api/articles`; the CTA message is the Markdown article body and its title is derived from the text/domain. | `DEVTO_API_KEY`, sent in `api-key`. | [Forem API v1](https://developers.forem.com/api/v1) |
| Mastodon | `POST {MASTODON_INSTANCE_URL}/api/v1/statuses` as URL-encoded form data. | `MASTODON_INSTANCE_URL`, `MASTODON_ACCESS_TOKEN`; token needs `write:statuses`. | [Statuses API](https://docs.joinmastodon.org/methods/statuses/) |
| Bluesky | `createSession`, then `repo.createRecord`; link facets use UTF-8 byte offsets. | `BLUESKY_HANDLE`, `BLUESKY_APP_PASSWORD` (use an app password), optional `BLUESKY_SERVICE_URL`. | [AT Protocol getting started](https://docs.bsky.app/docs/get-started) |
| Telegram | `POST https://api.telegram.org/bot{TOKEN}/sendMessage`; API-level `ok` is checked even on HTTP 200. | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`; the bot needs permission to post in the target chat/channel. | [Bot API: sendMessage](https://core.telegram.org/bots/api#sendmessage) |
| LinkedIn | `POST https://api.linkedin.com/rest/posts`; requires version and Rest.li headers. | `LINKEDIN_ACCESS_TOKEN`, `LINKEDIN_AUTHOR_URN`, `LINKEDIN_API_VERSION`; member authors need `w_member_social`; organization authors need `w_organization_social` and an eligible role. | [Posts API](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api) |

`LINKEDIN_API_VERSION` defaults to `202611`, the latest release listed in
LinkedIn's versioning documentation on 2026-11-30. LinkedIn versions are released
monthly and have sunset dates; check the [versioning](https://learn.microsoft.com/en-us/linkedin/marketing/versioning)
and [migration status](https://learn.microsoft.com/en-us/linkedin/marketing/integrations/migrations)
pages before changing or pinning this value. The application rejects malformed
values and versions outside the active `202601`–`202611` range verified on
2026-11-30. Refresh that validation range and default when adopting a later
monthly release; LinkedIn remains the authority on whether a version is active.

### How success is confirmed

The service does not retry POST operations: a network timeout can occur after
a provider has accepted a post, and retrying could duplicate it. A provider
failure is isolated to that platform.

- **DEV Community:** requires HTTP 201, an absolute returned article URL, and
  `published: true`. DEV is article-based; this short-message service creates
  a short article rather than a status update.
- **Mastodon:** requires a returned status ID, URL, and valid visibility.
  `public_access` is true only when the returned status says `public`.
- **Bluesky:** requires a complete session and a `createRecord` confirmation
  containing an AT URI and CID. The public URL is derived from that returned
  URI; session tokens are never returned or included in error details.
- **Telegram:** requires `ok: true`, a message ID, and a valid returned chat.
  Private chats/groups remain successful but have no public URL and report
  `public_access: false`. Public t.me links use the returned username and ID.
  Rate-limit errors include a validated retry delay when the API provides one.
- **LinkedIn:** requires HTTP 201 and a valid `x-restli-id`; the URL is built
  from that returned URN. The configured author must be a person or
  organization URN, and LinkedIn enforces actual token permissions.

API responses determine `status` and `posted_url`; a plausible-looking URL is
never generated after a missing or malformed confirmation. `public_access`
describes accessibility, not whether the operation itself succeeded.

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
  product and an OAuth token from the 3-legged flow. Member and organization
  author URNs require different permissions; organization publishing also
  requires an eligible organization role. Tokens expire. The OAuth login flow
  and permission introspection are not implemented here.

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
Root test discovery is restricted to `tests/`; the separate
`ai-prospect-discovery` application is excluded.

Integration tests use `httpx.MockTransport` with fake credentials and API
responses. They verify request shapes, error cases, confirmation data, token
redaction, result URLs and independent failure behavior; they do not establish
that a live account has the required access or that a third-party service has
not changed its behavior.

Run just the mocked platform and end-to-end integration tests with:

```powershell
python -m pytest tests/test_platforms.py tests/test_integration.py -v
```

### Diagnosing common provider errors

- Check `/platforms` for missing local credentials; this endpoint does not
  validate credentials with a live API request.
- `401` generally means an invalid/expired token or wrong API key.
- `403` generally means missing scopes, product access, chat permissions, or
  organization roles.
- `422`/validation errors commonly indicate platform-specific content limits
  or a malformed payload.
- `429` means the provider rate-limited the request. The service reports the
  response and does not retry automatically.
- LinkedIn's API-version errors require checking the current migration status
  and setting an active `LINKEDIN_API_VERSION`.

For manual live verification, configure one platform at a time and send a
message to a test account or private destination where possible. A request to
`POST /posting` is a real publish attempt for every configured integration;
`POST /posting/preview` only validates the message and checks local
configuration.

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
