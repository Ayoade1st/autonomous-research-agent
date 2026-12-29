from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from research_agent.config import Settings


def build_chat_model(settings: Settings) -> BaseChatModel:
    if settings.research_model_provider == "ollama":
        return ChatOllama(
            model=settings.research_model_name,
            base_url=settings.ollama_base_url,
            temperature=settings.research_model_temperature,
        )

    if settings.research_model_provider == "openai":
        if not settings.openai_api_key:
            raise ValueError(
                "OPENAI_API_KEY is required when "
                "RESEARCH_MODEL_PROVIDER=openai"
            )

        return ChatOpenAI(
            model=settings.research_model_name,
            api_key=settings.openai_api_key,
            temperature=settings.research_model_temperature,
            timeout=settings.research_request_timeout_seconds,
            max_retries=2,
        )

    raise ValueError(
        f"Unsupported model provider: {settings.research_model_provider}"
    )