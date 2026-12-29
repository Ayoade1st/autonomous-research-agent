from typing import Any, TypedDict


class ResearchState(TypedDict, total=False):
    # Only JSON-compatible primitives and dictionaries enter checkpoint state.
    request: dict[str, Any]
    plan: dict[str, Any]
    sources: list[dict[str, Any]]
    report: dict[str, Any] | None
    pending_queries: list[str]
    completed_queries: list[str]
    evidence_gaps: list[str]
    evidence_sufficient: bool
    quality_score: float
    iteration: int
    max_iterations: int
    max_search_queries: int
    errors: list[str]
    citation_valid: bool
    citation_errors: list[str]
    status: str
