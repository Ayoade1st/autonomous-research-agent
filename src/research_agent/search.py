from collections.abc import Sequence
from typing import Any

from tavily import AsyncTavilyClient
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from research_agent.config import Settings
from research_agent.models import SourceDocument


class SearchProviderError(RuntimeError):
    pass


class TavilySearchProvider:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = AsyncTavilyClient(api_key=settings.tavily_api_key)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type((TimeoutError, ConnectionError)),
        reraise=True,
    )
    async def search(self, query: str) -> list[SourceDocument]:
        try:
            response: dict[str, Any] = await self._client.search(
                query=query,
                search_depth="advanced",
                max_results=self._settings.research_max_results_per_query,
                include_answer=False,
                include_raw_content=True,
            )
        except Exception as exc:
            raise SearchProviderError(
                f"Tavily search failed for query: {query}"
            ) from exc

        documents: list[SourceDocument] = []

        for result in response.get("results", []):
            url = result.get("url")
            if not url:
                continue

            content = (
                result.get("raw_content")
                or result.get("content")
                or ""
            ).strip()

            if not content:
                continue

            documents.append(
                SourceDocument.create(
                    url=url,
                    title=result.get("title") or url,
                    content=content,
                    provider="tavily",
                    score=result.get("score"),
                    published_at=result.get("published_date"),
                    metadata={"query": query},
                )
            )

        return documents


def deduplicate_sources(
    documents: Sequence[SourceDocument],
) -> list[SourceDocument]:
    by_url: dict[str, SourceDocument] = {}

    for document in documents:
        key = str(document.url).rstrip("/").lower()
        existing = by_url.get(key)

        if existing is None:
            by_url[key] = document
            continue

        existing_score = existing.score or 0
        incoming_score = document.score or 0

        if incoming_score > existing_score:
            by_url[key] = document

    return list(by_url.values())