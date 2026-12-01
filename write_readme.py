#!/usr/bin/env python
import os

readme = """# Automated Multi-Platform Posting System

## Project Overview

**Automated Multi-Platform Posting System** is a FastAPI-based service that publishes short messages containing a call-to-action (CTA) link across multiple third-party platforms. The system is designed for reliability, security, and maintainability, making it suitable for controlled production deployment.

### Business Problem

Organizations and individuals often need to broadcast messages across multiple social platforms simultaneously. Manually posting to each platform is time-consuming and error-prone. This system automates the process while maintaining platform-specific requirements and content formats.

### Project Objectives

- Provide a single API endpoint to publish messages to five major platforms
- Ensure platform-specific content compliance (character limits, URL validation, formatting)
- Isolate failures per platform (one platform's error does not stop others)
- Maintain persistent idempotency to prevent duplicate posts on retry
- Protect credentials and prevent unauthorized access
- Support reliable retry and reconciliation of uncertain outcomes
- Enable production deployment with proper security and observability

### System Architecture

```mermaid
graph TD
    API[API Client] -->|POST /posting| FastAPI[FastAPI Application]
    FastAPI -->|coordinate| PostingService[PostingService]
    PostingService -->|platform 1| Platform1[DEV Community]
    PostingService -->|platform 2| Platform2[Mastodon]
    PostingService -->|platform 3| Platform3[Bluesky]
    PostingService -->|platform 4| Platform4[Telegram]
    PostingService -->|platform 5| Platform5[LinkedIn]
    PostingService -->|audit| Logger[Structured Logger]
    PostingService -->|idempotency| DB[(SQLite Idempotency Store)]

    style FastAPI fill:#e1f5fe,stroke:#0b5397,stroke-width:2px
    style PostingService fill:#ffe0b2,stroke:#bf360c,stroke-width:2px
```

### Technology Stack

- **Framework**: FastAPI (Python 3.12+)
- **HTTP Client**: httpx (async)
- **Validation**: Pydantic v2
- **Database**: SQLite (persistent idempotency store)
- **Testing**: pytest with httpx.MockTransport
- **Container**: Docker with python:3.12-slim
- **Security**: API key authentication, rate limiting, credential redaction
- **Observability**: Structured JSON logging, request IDs

### Supported Platform Integrations

| Platform | API | Authentication | Content Limits |
|----------|-----|---------------|----------------|
| DEV Community (Forem) | POST /api/articles | `api-key` header | 200 characters (message + URL) |
| Mastodon | POST /api/v1/statuses | Bearer access token | Platform-dependent |
| Bluesky (AT Protocol) | POST xrpc/com.atproto.repo.createRecord | App password exchange | 200 characters |
| Telegram | POST /bot{bot_token}/sendMessage | Bot token + chat ID | 200 characters (recommended) |
| LinkedIn | POST /rest/posts | OAuth 2.0 token + author URN | 300 characters |

### Folder Structure

```
automated-multi-platform-posting/
├── app/
│   ├── __init__.py          # Package init
│   ├── main.py              # FastAPI app, routes, middleware
│   ├── config.py            # Settings from environment variables
│   ├── auth.py              # API key authentication
│   ├── database.py          # SQLite idempotency store
│   ├── idempotency.py       # Persistent idempotency manager
│   ├── platforms/           # Five platform integrations
│   │   ├── __init__.py
│   │   ├── base.py          # Base platform class
│   │   ├── devto.py         # DEV Community integration
│   │   ├── mastodon.py      # Mastodon integration
│   │   ├── bluesky.py       # Bluesky integration
│   │   ├── telegram.py      # Telegram integration
│   │   └── linkedin.py      # LinkedIn integration
│   ├── schemas/             # Pydantic request/response models
│   │   ├── __init__.py
│   │   ├── request.py       # PostingRequest schema
│   │   └── response.py      # PlatformResult, PostingResponse schemas
│   ├── platforms/           # (same as above)
│   ├── services/            # Business logic
│   │   └── posting_service.py
│   ├── middleware/          # Request pipeline middleware
│   │   ├── __init__.py
│   │   ├── request_id.py    # Request ID generation
│   │   ├── security_headers.py  # Security headers
│   │   ├── body_size.py     # Max request body size
│   │   └── rate_limit.py    # Per-caller rate limiting
│   └── utils/               # Utility modules
│       ├── __init__.py
│       ├── logging_config.py # Structured JSON logging
│       ├── exception_handlers.py
│       └── text.py           # Text processing helpers
├── tests/                   # Comprehensive test suite
│   ├── __init__.py
│   ├── test_api.py          # API endpoint tests
│   ├── test_config.py       # Configuration tests
│   ├── test_platforms.py    # Platform integration tests
│   ├── test_posting_service.py  # PostingService tests
│   ├── test_validation.py   # Input validation tests
│   └── test_security.py     # Security, idempotency, reliability tests
├── .github/workflows/ci.yml  # CI/CD pipeline
├── Dockerfile               # Production Docker image
├── .dockerignore           # Docker build context exclusions
├── requirements.txt         # Pinned dependencies
├── .gitignore              # Git ignore rules
├── README.md               # This document
└── .env.example            # Environment variable examples
"""

# Write the file
with open('README.md', 'w') as f:
    f.write(readme)

print('README.md written successfully')
"
python write_readme.py