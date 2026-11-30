"""Tests for the FastAPI application."""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestHealthEndpoint:
    """Tests for the /health endpoint."""

    def test_health_endpoint(self):
        """Test the health endpoint returns correct response."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["application"] == "AI-Powered Multi-Platform Prospect Discovery API"
        assert data["version"] == "1.0.0"

    def test_health_endpoint_json(self):
        """Test health endpoint returns JSON format."""
        response = client.get("/health")
        assert response.headers["content-type"] == "application/json"


class TestProspectDiscoveryEndpoint:
    """Tests for the /prospect-discovery endpoint."""

    def test_valid_query(self):
        """Test valid query processing."""
        response = client.post(
            "/prospect-discovery",
            json={"query": "Football lovers in Washington DC in USA"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["query_understanding"] is not None
        assert data["query_understanding"]["interest"] == "Football"
        assert data["query_understanding"]["audience"] == "Football lovers"
        assert data["query_understanding"]["location"] is not None
        assert data["query_understanding"]["target_type"] == "individual"

    def test_empty_query(self):
        """Test empty query rejection."""
        response = client.post(
            "/prospect-discovery",
            json={"query": ""},
        )
        assert response.status_code == 422  # Unprocessable Entity

    def test_whitespace_query(self):
        """Test whitespace-only query rejection."""
        response = client.post(
            "/prospect-discovery",
            json={"query": "   "},
        )
        assert response.status_code == 422

    def test_missing_query(self):
        """Test missing query field."""
        response = client.post(
            "/prospect-discovery",
            json={},
        )
        assert response.status_code == 422

    def test_invalid_json(self):
        """Test invalid JSON body."""
        response = client.post(
            "/prospect-discovery",
            content="not json",
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422


class TestAPIStartup:
    """Tests for application startup."""

    def test_app_instance(self):
        """Test that the FastAPI app is properly created."""
        assert app is not None
        assert app.title == "AI-Powered Multi-Platform Prospect Discovery API"
        assert app.version == "1.0.0"

    def test_docs_endpoint(self):
        """Test that Swagger docs are available."""
        response = client.get("/docs")
        assert response.status_code == 200