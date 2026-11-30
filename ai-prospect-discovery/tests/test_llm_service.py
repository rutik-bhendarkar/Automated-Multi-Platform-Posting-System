"""Tests for the LLM service."""

import pytest
from unittest.mock import patch, MagicMock

from app.services.llm_service import (
    LLMResponse,
    LLMSettings,
    MockedLLMProvider,
    QueryExtractionPrompt,
)


class TestLLMResponse:
    """Tests for LLMResponse model."""

    def test_default_values(self):
        """Test LLMResponse default values."""
        response = LLMResponse()
        assert response.success is False
        assert response.data is None
        assert response.raw_response is None
        assert response.error is None
        assert response.provider is None
        assert response.model_name is None
        assert response.execution_time == 0.0

    def test_successful_response(self):
        """Test LLMResponse with successful data."""
        response = LLMResponse(
            success=True,
            data={"interest": "Football", "audience": "Football lovers"},
            raw_response='{"interest": "Football"}',
            provider="openai",
            model_name="gpt-4",
        )
        assert response.success is True
        assert response.data == {"interest": "Football", "audience": "Football lovers"}
        assert response.provider == "openai"
        assert response.model_name == "gpt-4"


class TestLLMSettings:
    """Tests for LLMSettings model."""

    def test_default_settings(self):
        """Test LLMSettings with default values."""
        settings = LLMSettings()
        assert settings.provider == "mocked"
        assert settings.model == "mock-model"
        assert settings.api_key == ""
        assert settings.temperature == 0.7
        assert settings.max_tokens == 1000

    def test_custom_settings(self):
        """Test LLMSettings with custom values."""
        settings = LLMSettings(
            provider="openai",
            model="gpt-4",
            api_key="sk-test-123",
            temperature=0.5,
            max_tokens=500,
        )
        assert settings.provider == "openai"
        assert settings.model == "gpt-4"
        assert settings.api_key == "sk-test-123"
        assert settings.temperature == 0.5
        assert settings.max_tokens == 500


class TestMockedLLMProvider:
    """Tests for MockedLLMProvider."""

    def test_mocked_provider_success(self):
        """Test mocked LLM provider returns successful response."""
        provider = MockedLLMProvider(error=False, timeout=False)
        response = provider.generate(
            prompt="Test prompt", temperature=0.7, max_tokens=100
        )
        assert response.success is True
        assert response.data is not None
        assert response.provider == "mocked"

    def test_mocked_provider_with_error(self):
        """Test mocked LLM provider returns error response."""
        provider = MockedLLMProvider(error=True, timeout=False)
        response = provider.generate(
            prompt="Test prompt", temperature=0.7, max_tokens=100
        )
        assert response.success is False
        assert response.error == "Invalid API key: Authentication failed"

    def test_mocked_provider_timeout(self):
        """Test mocked LLM provider returns timeout response."""
        provider = MockedLLMProvider(error=False, timeout=True)
        response = provider.generate(
            prompt="Test prompt", temperature=0.7, max_tokens=100
        )
        assert response.success is False
        assert "timed out" in response.error

    def test_mocked_provider_extracts_query_understanding(self):
        """Test mocked provider extracts query understanding."""
        provider = MockedLLMProvider(error=False, timeout=False)
        response = provider.generate(
            prompt="User Query: \"Football lovers in Washington DC in USA\"",
            temperature=0.7,
            max_tokens=100,
        )
        assert response.success is True
        data = response.data
        assert data["interest"] == "Football" or data["audience"] == "Football lovers"
        assert data["target_type"] in ["individual", "business", "unknown"]


class TestQueryExtractionPrompt:
    """Tests for QueryExtractionPrompt."""

    def test_format_prompt(self):
        """Test prompt formatting."""
        prompt_template = QueryExtractionPrompt()
        formatted = prompt_template.format_prompt("Test query")
        assert "Test query" in formatted
        assert "User Query:" in formatted

    def test_get_instruction(self):
        """Test getting instruction from prompt."""
        prompt_template = QueryExtractionPrompt()
        instruction = prompt_template.get_instruction()
        assert "AI assistant" in instruction