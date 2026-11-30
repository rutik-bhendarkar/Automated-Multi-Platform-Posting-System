"""Main FastAPI application module."""

from fastapi import FastAPI

app = FastAPI(
    title="AI-Powered Multi-Platform Prospect Discovery API",
    description="A Python FastAPI application that accepts natural-language prospect discovery queries, understands the target audience, interests, and geographical location, and prepares structured search parameters for multi-platform prospect discovery.",
    version="1.0.0",
)


@app.get("/health", tags=["health"])
async def health_check() -> dict:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "application": "AI-Powered Multi-Platform Prospect Discovery API",
        "version": "1.0.0",
    }


# Centralized exception handler will be added later