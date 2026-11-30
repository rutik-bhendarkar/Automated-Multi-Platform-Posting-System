# AI-Powered Multi-Platform Prospect Discovery API

## Project Overview

A Python FastAPI application that accepts natural-language prospect discovery queries, understands the target audience, interests, and geographical location, and prepares structured search parameters for multi-platform prospect discovery.

## Assignment Objective

Build a backend API for technical recruitment assessment by Dxora Technologies that:
- Accepts natural-language queries like "Football lovers in Washington DC in USA"
- Extracts structured parameters: interest, audience, location (city/state/country), and target_type
- Provides a foundation for multi-platform prospect discovery (Part 1 foundation)
- Uses clean architecture with modular programming
- Validates input using Pydantic schemas
- Supports mocked LLM services for testing

## Technology Stack

- **Framework**: FastAPI (Python 3.x)
- **Data Validation**: Pydantic
- **HTTP Client**: httpx (for future platform integrations)
- **Configuration**: Python dotenv with Pydantic Settings
- **Testing**: pytest
- **Logging**: Python standard library logging

## Part 1 Implementation Scope

This implementation establishes the foundation for the AI-Powered Multi-Platform Prospect Discovery API, including:

1. **Project Structure**: Organized module layout following clean architecture principles
2. **FastAPI Application**: Configured with health endpoint, Swagger documentation, and exception handling
3. **Configuration Management**: Environment variable-based configuration with `.env.example`
4. **Pydantic Schemas**: Request/response models for query validation and structured data
5. **Query Understanding Service**: Natural language parsing to extract interest, audience, location, and target_type
6. **LLM Service Architecture**: Provider-independent interface with mocked provider for testing
7. **API Endpoint**: `POST /prospect-discovery` for query processing
8. **Error Handling**: Comprehensive validation and error responses with appropriate HTTP status codes
9. **Security**: Secret redaction, no hardcoded credentials, safe error logging
10. **Testing**: Comprehensive pytest test suite

## Architecture Diagram

```
ai-prospect-discovery/
│
├── app/
│   ├── main.py          # FastAPI application entry point
│   ├── config.py        # Configuration management via Pydantic Settings
│   ├── schemas.py       # Pydantic data models (request/response)
│   ├── models/          # Domain models (Prospect, SocialLink)
│   ├── services/        # Business logic (Query Understanding, LLM Service)
│   ├── api/             # API routes and endpoints
│   └── utils/           # Utilities (validators, logging)
│
├── tests/               # pytest test suite
├── .env.example         # Environment variable placeholders
├── requirements.txt     # Python dependencies
└── README.md            # Project documentation
```

## Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and configure as needed
4. Run the application:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 4000
   ```

## API Documentation

- **Swagger UI**: `http://localhost:4000/docs`
- **Health Endpoint**: `GET /health`
- **Prospect Discovery**: `POST /prospect-discovery`

### Health Endpoint

```
GET /health
```

Response:
```json
{
  "status": "healthy",
  "application": "AI-Powered Multi-Platform Prospect Discovery API",
  "version": "1.0.0"
}
```

### Prospect Discovery Endpoint

```
POST /prospect-discovery
```

Request:
```json
{
  "query": "Football lovers in Washington DC in USA"
}
```

Response (successful query understanding):
```json
{
  "success": true,
  "query_understanding": {
    "interest": "Football",
    "audience": "Football lovers",
    "location": {
      "city": "Washington DC",
      "state": "District of Columbia",
      "country": "USA"
    },
    "target_type": "individual"
  },
  "error": null,
  "raw_llm_response": null
}
```

Response (invalid query):
```json
{
  "success": false,
  "query_understanding": null,
  "error": "Query must not be empty",
  "raw_llm_response": null
}
```

## Current Implementation Limitations

- Multi-platform prospect discovery (Google, LinkedIn, X, etc.) is **not yet implemented**
- Actual LLM provider integration (OpenAI, Google Gemini, Anthropic) is **not yet configured**
- The discovery pipeline returns 503 Service Unavailable until fully integrated
- Query understanding uses pattern matching and heuristics (not real LLM calls by default)
- Location extraction supports common patterns but may not handle all geographical formats

## Test Execution

Run the test suite:
```bash
pytest tests/ -v
```

Specific test files:
```bash
pytest tests/test_api.py -v
pytest tests/test_query_service.py -v
pytest tests/test_schemas.py -v
pytest tests/test_llm_service.py -v
```

## Upcoming Development Stages

- **Part 2**: Google Custom Search integration
- **Part 3**: LinkedIn profile search
- **Part 4**: X/Twitter user discovery
- **Part 5**: YouTube channel/content discovery
- **Part 6**: LLM provider comparison and final selection

## Project Status

Part 1 Foundation complete. The application is operational with query understanding
capabilities using pattern matching and a mocked LLM provider. Multi-platform discovery
will be added in subsequent parts.