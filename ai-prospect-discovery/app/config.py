"""Configuration management using Pydantic Settings."""

from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigurator


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application configuration
    app_name: str = Field(default="AI-Powered Multi-Platform Prospect Discovery API", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    app_debug: bool = Field(default=False, alias="APP_DEBUG")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=4000, alias="APP_PORT")

    # LLM configuration
    llm_provider: str = Field(default="", alias="LLM_PROVIDER")
    llm_model: str = Field(default="", alias="LLM_MODEL")
    llm_api_key: str = Field(default="", alias="LLM_API_KEY")

    # Google Custom Search configuration
    google_search_api_key: str = Field(default="", alias="GOOGLE_SEARCH_API_KEY")
    google_search_engine_id: str = Field(default="", alias="GOOGLE_SEARCH_ENGINE_ID")

    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Application behavior
    max_query_length: int = Field(default=500, alias="MAX_QUERY_LENGTH")

    # Feature flags
    enable_prospect_discovery: bool = Field(default=False, alias="ENABLE_PROSPECT_DISCOVERY")

    class Config:
        """Pydantic configuration."""

        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Singleton instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get or create the singleton settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


# Convenience functions for fast access
def get_app_name() -> str:
    """Get the application name."""
    return get_settings().app_name


def get_app_env() -> str:
    """Get the application environment."""
    return get_settings().app_env


def get_log_level() -> str:
    """Get the logging level."""
    return get_settings().log_level


def is_prospect_discovery_enabled() -> bool:
    """Check if prospect discovery is enabled."""
    return get_settings().enable_prospect_discovery


def get_max_query_length() -> int:
    """Get the maximum query length."""
    return get_settings().max_query_length