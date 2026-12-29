from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    research_model_provider: Literal["ollama", "openai"] = "ollama"
    research_model_name: str = "qwen3:8b"
    research_model_temperature: float = Field(default=0.1, ge=0.0, le=2.0)

    ollama_base_url: str = "http://localhost:11434"
    openai_api_key: str | None = None
    tavily_api_key: str

    research_max_results_per_query: int = Field(default=5, ge=1, le=20)
    research_max_queries: int = Field(default=4, ge=1, le=12)
    research_request_timeout_seconds: float = Field(default=30, ge=1, le=180)


@lru_cache
def get_settings() -> Settings:
    return Settings()