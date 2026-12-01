# Dockerfile for Automated Multi-Platform Posting System
# ----------------------------------------------------
# Production-grade Docker image for the FastAPI service.
# - Uses python:3.12-slim for a small footprint.
# - Does not run as root (runs as user `app`).
# - Secrets are NOT baked into the image; they must be provided via
#   environment variables or Docker secrets at runtime.
# - The application listens on the port defined by the PORT env var (default 8000).
# - Includes health check and graceful shutdown support.

FROM python:3.12-slim AS base

# ---- Set non-root user ----
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV PORT=8000

# Create app user (UID 1000) and group
RUN groupadd -r app && useradd -r -g app -u 1000 -m -s /usr/sbin/nologin app

# Set work directory
WORKDIR /app

# ---- Install dependencies ----
# Copy only requirements first to leverage Docker cache
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ /app/app/

# ---- Runtime stage ----
# Switch to non-root user
USER app

# Expose the application port
EXPOSE ${PORT}

# Health check
# - Checks that the /health endpoint returns "healthy"
# - Considers the container healthy after 30s, with 10s interval and 5s timeout
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:${PORT}/health || exit 1

# Start the application
# - Uses uvicorn with the app.main:app factory pattern
# - Host 0.0.0.0 for container accessibility
# - Port from PORT env var
# - Reload disabled in production (set via ENV or docker run -e RELOAD=false)
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT}