from typing import TypedDict

from research_agent.models import (
    ResearchRequest,
    SearchPlan,
    SourceDocument,
    ResearchReport,
)


class ResearchState(TypedDict, total=False):

    # Original user request
    request: ResearchRequest

    # Research plan
    plan: SearchPlan

    # Queries waiting to execute
    pending_queries: list[str]

    # Queries already executed
    completed_queries: list[str]

    # Retrieved evidence
    sources: list[SourceDocument]

    # Missing evidence
    evidence_gaps: list[str]

    # Research iteration counter
    iteration: int

    # Maximum allowed iterations
    max_iterations: int

    # Maximum total search queries
    max_search_queries: int

    # Evaluation result
    evidence_sufficient: bool

    # Final research report
    report: ResearchReport | None

    # Execution errors
    errors: list[str]

    # Citation validation results
    citation_valid: bool
    citation_errors: list[str]