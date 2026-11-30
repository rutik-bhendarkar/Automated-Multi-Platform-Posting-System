"""LLM Service for query understanding."""

from __future__ import annotations

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, validator


class LLMResponse(BaseModel):
    """Standardized LLM response."""

    success: bool = Field(default=False, description="Whether LLM call succeeded")
    data: Optional[Dict[str, Any]] = Field(
        default=None, description="Parsed data from LLM"
    )
    raw_response: Optional[str] = Field(
        default=None, description="Raw LLM response"
    )
    error: Optional[str] = Field(default=None, description="Error message")
    provider: Optional[str] = Field(default=None, description="LLM provider")
    model_name: Optional[str] = Field(default=None, description="Model name")
    execution_time: float = Field(
        default=0.0, description="Execution time in seconds"
    )


class LLMSettings(BaseModel):
    """Settings for LLM configuration."""

    provider: str = Field(
        default="mocked", description="LLM provider name"
    )
    model: str = Field(
        default="mock-model", description="Model name"
    )
    api_key: str = Field(
        default="", description="API key for the LLM provider"
    )
    base_url: str = Field(
        default="", description="Base URL for the API endpoint"
    )
    temperature: float = Field(
        default=0.7, ge=0.0, le=2.0, description="Sampling temperature"
    )
    max_tokens: int = Field(
        default=1000, ge=1, le=4000, description="Maximum tokens to generate"
    )

    class Config:
        """Pydantic configuration."""
        use_enum_values = False


class LLMProvider(Protocol):
    """Protocol for LLM providers."""

    def generate(
        self, prompt: str, temperature: float = 0.7, max_tokens: int = 1000
    ) -> LLMResponse:
        """Generate a response from the LLM.

        Args:
            prompt: The prompt to send to the LLM.
            temperature: Sampling temperature (0-1).
            max_tokens: Maximum tokens to generate.

        Returns:
            LLMResponse with the result.
        """
        ...


class MockedLLMProvider:
    """Mocked LLM provider for testing and development without API keys."""

    def __init__(self, error: bool = False, timeout: bool = False) -> None:
        """Initialize the mocked LLM provider.

        Args:
            error: If True, return an authentication error.
            timeout: If True, return a timeout error.
        """
        self.error = error
        self.timeout = timeout

    def generate(
        self, prompt: str, temperature: float = 0.7, max_tokens: int = 1000
    ) -> LLMResponse:
        """Generate a mocked LLM response for testing.

        Args:
            prompt: The prompt to send (ignored in mocked mode).
            temperature: Sampling temperature (ignored in mocked mode).
            max_tokens: Maximum tokens to generate (ignored in mocked mode).

        Returns:
            LLMResponse with mocked structured data.
        """
        import time
        import json

        start_time = time.time()

        # Simulate API delay
        time.sleep(0.1 if not self.timeout else 5.0)

        # Check for timeout
        if self.timeout:
            return LLMResponse(
                success=False,
                error="LLM request timed out after 30 seconds",
                provider="mocked",
                model_name="mock-model",
                execution_time=time.time() - start_time,
            )

        # Check for error
        if self.error:
            return LLMResponse(
                success=False,
                error="Invalid API key: Authentication failed",
                provider="mocked",
                model_name="mock-model",
                execution_time=time.time() - start_time,
            )

        # Return structured mock response
        prompt_template = QueryExtractionPrompt()
        formatted_prompt = prompt_template.format_prompt(prompt)
        mock_data = self._extract_mock_data(formatted_prompt)

        return LLMResponse(
            success=True,
            data=mock_data,
            raw_response=json.dumps(mock_data),
            provider="mocked",
            model_name="mock-model",
            execution_time=time.time() - start_time,
        )

    def _extract_mock_data(self, prompt: str) -> Dict[str, Any]:
        """Extract mock data from the prompt based on query patterns.

        Args:
            prompt: The full prompt including the user query.

        Returns:
            Dictionary with structured query understanding data.
        """
        import re

        # Try to extract the user query from the prompt
        query = ""
        if "User Query:" in prompt:
            parts = prompt.split("User Query:")
            if len(parts) > 1:
                query = parts[1].split('"')[1] if '"' in parts[1] else parts[1].strip()

        # Default mock data
        result: Dict[str, Any] = {
            "interest": None,
            "audience": None,
            "location": {"city": None, "state": None, "country": None},
            "target_type": "unknown",
        }

        # Simple pattern matching for common queries
        query_lower = query.lower().strip()

        # Interest/audience patterns
        if "football" in query_lower or "soccer" in query_lower:
            result["interest"] = "Football"
            result["audience"] = "Football lovers"
        elif "cricket" in query_lower:
            result["interest"] = "Cricket"
            result["audience"] = "Cricket lovers"
        elif "digital marketing" in query_lower or "marketing" in query_lower:
            result["interest"] = "Digital marketing"
            result["audience"] = "Agency owners"
        elif "startup" in query_lower or "startups" in query_lower:
            result["interest"] = "Startups"
            result["audience"] = "Startup founders"
        elif "restaurant" in query_lower or "restaurants" in query_lower:
            result["interest"] = "Restaurants"
            result["audience"] = "Restaurant owners"

        # Location patterns
        # Pattern: "in City, State Country"
        city_state_match = re.search(
            r"in\s+(.+?),\s*(\S+?)\s+(\S+)$", query_lower
        )
        if city_state_match:
            result["location"]["city"] = city_state_match.group(1).strip()
            result["location"]["state"] = city_state_match.group(2).strip()
            result["location"]["country"] = city_state_match.group(3).strip()
        else:
            # Pattern: "in City Country"
            city_country_match = re.search(r"in\s+(.+?)$", query_lower)
            if city_country_match:
                location_text = city_country_match.group(1).strip()
                parts = location_text.split()
                if len(parts) >= 2:
                    result["location"]["city"] = " ".join(parts[:-1])
                    result["location"]["country"] = parts[-1]

        # Target type determination
        if any(kw in query_lower for kw in ["owners", "founders", "agency", "business"]):
            result["target_type"] = "business"
        elif any(kw in query_lower for kw in ["lovers", "enthusiasts", "fans"]):
            result["target_type"] = "individual"
        else:
            # Default: individual for general interests
            result["target_type"] = "individual"

        return result


class QueryExtractionPrompt:
    """Prompt template for extracting query understanding from natural language."""

    def __init__(self) -> None:
        """Initialize the prompt template."""
        self._system_prompt = """You are an AI assistant that extracts structured search parameters 
        from natural language prospect discovery queries. Your task is to understand the user's 
        natural-language query and extract: interest, audience, location (city, state, country), 
        and target_type. Return structured JSON only. Use null for information that cannot be 
        confidently identified. Avoid inventing information."""

    def format_prompt(self, query: str) -> str:
        """Format the prompt with the given query.

        Args:
            query: The natural language query string.

        Returns:
            formatted prompt string.
        """
        return f"""{self._system_prompt}

User Query: "{query}"

Extract the following structured information:
- interest: The primary interest or profession mentioned
- audience: The target audience or group description
- location: An object with city, state, and country (use null if unavailable)
- target_type: individual, business, organization, or unknown

Return ONLY a valid JSON object with these fields. Do not include any other text,
explanations, or markdown formatting."""

    def get_instruction(self) -> str:
        """Get the instruction portion of the prompt."""
        return self._system_prompt