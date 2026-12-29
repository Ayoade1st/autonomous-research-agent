from datetime import datetime, timezone
from enum import StrEnum
from hashlib import sha256
from typing import Any

from pydantic import BaseModel, Field, HttpUrl, field_validator


class ResearchDepth(StrEnum):
    QUICK = "quick"
    STANDARD = "standard"
    DEEP = "deep"


class ResearchRequest(BaseModel):
    topic: str = Field(min_length=5, max_length=2_000)
    objective: str | None = Field(default=None, max_length=2_000)
    depth: ResearchDepth = ResearchDepth.STANDARD
    date_range: str | None = None
    required_domains: list[str] = Field(default_factory=list)
    excluded_domains: list[str] = Field(default_factory=list)

    @field_validator("topic")
    @classmethod
    def normalize_topic(cls, value: str) -> str:
        return " ".join(value.split())


class SearchPlan(BaseModel):
    objective: str
    queries: list[str] = Field(min_length=1, max_length=12)
    expected_sections: list[str] = Field(min_length=1)
    completion_criteria: list[str] = Field(min_length=1)


class SourceDocument(BaseModel):
    source_id: str
    url: HttpUrl
    title: str
    content: str
    score: float | None = None
    published_at: str | None = None
    retrieved_at: datetime
    provider: str
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def create(
        cls,
        *,
        url: str,
        title: str,
        content: str,
        provider: str,
        score: float | None = None,
        published_at: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> "SourceDocument":
        canonical_material = f"{url}\n{title}".encode("utf-8")
        source_id = sha256(canonical_material).hexdigest()[:16]

        return cls(
            source_id=source_id,
            url=url,
            title=title or url,
            content=content.strip(),
            score=score,
            published_at=published_at,
            retrieved_at=datetime.now(timezone.utc),
            provider=provider,
            metadata=metadata or {},
        )


class Citation(BaseModel):
    source_id: str
    title: str
    url: HttpUrl


class ResearchReport(BaseModel):
    title: str
    executive_summary: str
    report_markdown: str
    limitations: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )