import asyncio
import json
import re

from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
)

from research_agent.models import (
    ResearchReport,
    SourceDocument,
)

from research_agent.search import deduplicate_sources
from research_agent.graph.state import ResearchState
from research_agent.graph.schemas import EvidenceEvaluation


#CITATION_PATTERN = re.compile(r"\[([a-f0-9]{16})\]")
CITATION_PATTERN = re.compile(r"\[source:([A-Za-z0-9_-]+)\]")


class ResearchNodes:
    def __init__(self, service):
        self.service = service
    
    def route_after_evaluation(
        state: ResearchState,
    ) -> str:
        if state.get("evidence_sufficient", False):
            return "synthesize"
        iteration = state.get("iteration", 0)
        max_iterations = state.get("max_iterations", 3)
        completed = state.get("completed_queries", [])
        max_queries = state.get("max_search_queries", 12)
        pending = state.get("pending_queries", [])
        can_continue = (
            iteration < max_iterations
            and len(completed) < max_queries
            and bool(pending)
        )
        if can_continue:
            return "search_sources"
        if not state.get("sources"):
            return "research_failed"
        return "synthesize"

 

    async def validate_request(
        self,
        state: ResearchState,
    ) -> dict:

        request = state["request"]

        if not request.topic.strip():
            raise ValueError("Research topic cannot be empty")

        return {
            "iteration": 0,
            "completed_queries": [],
            "sources": [],
            "evidence_gaps": [],
            "evidence_sufficient": False,
            "errors": [],
            "citation_valid": False,
            "citation_errors": [],
            "report": None,
        }

    async def create_plan(
        self,
        state: ResearchState,
    ) -> dict:

        plan = await self.service.create_plan(
            state["request"]
        )

        return {
            "plan": plan,
            "pending_queries": plan.queries,
        }

    async def generate_queries(
        self,
        state: ResearchState,
    ) -> dict:

        plan = state["plan"]

        completed = set(
            state.get("completed_queries", [])
        )

        remaining = [
            query
            for query in plan.queries
            if query not in completed
        ]

        return {
            "pending_queries": remaining,
        }

    async def search_sources(
        self,
        state: ResearchState,
    ) -> dict:

        queries = state.get("pending_queries", [])

        completed = state.get(
            "completed_queries", []
        )

        max_queries = state.get(
            "max_search_queries", 12
        )

        remaining_budget = max(
            0,
            max_queries - len(completed),
        )

        executable_queries = [
            query
            for query in queries
            if query not in completed
        ][:remaining_budget]

        if not executable_queries:
            return {
                "pending_queries": [],
                "iteration": (
                    state.get("iteration", 0) + 1
                ),
            }

        results = await asyncio.gather(
            *[
                self.service._search_provider.search(
                    query
                )
                for query in executable_queries
            ],
            return_exceptions=True,
        )

        new_sources: list[SourceDocument] = []
        errors = list(state.get("errors", []))

        for query, result in zip(
            executable_queries,
            results,
        ):
            if isinstance(result, BaseException):
                errors.append(
                    f"Search failed for {query}: "
                    f"{type(result).__name__}"
                )
                continue

            new_sources.extend(result)

        all_sources = deduplicate_sources(
            [
                *state.get("sources", []),
                *new_sources,
            ]
        )

        updated_completed = list(
            dict.fromkeys(
                [
                    *completed,
                    *executable_queries,
                ]
            )
        )

        return {
            "sources": all_sources,
            "completed_queries": updated_completed,
            "pending_queries": [],
            "iteration": (
                state.get("iteration", 0) + 1
            ),
            "errors": errors,
        }
    async def research_failed(
        state: ResearchState,
    ) -> dict:
        
        return {
            "errors": [
                *state.get("errors", []),
                "Research could not retrieve usable evidence.",
            ],
            "citation_valid": False,
        }
    

    async def evaluate_evidence(
        self,
        state: ResearchState,
    ) -> dict:

        sources = state.get("sources", [])

        if not sources:
            return {
                "evidence_sufficient": False,
                "evidence_gaps": [
                    "No usable evidence was retrieved."
                ],
                "pending_queries": [],
            }

        plan = state["plan"]

        source_summaries = [
            {
                "source_id": source.source_id,
                "title": source.title,
                "url": str(source.url),
                "content_excerpt": source.content[:1500],
            }
            for source in sources[:30]
        ]

        evaluator = (
            self.service._model
            .with_structured_output(
                EvidenceEvaluation
            )
        )

        prompt = {
            "objective": plan.objective,
            "completion_criteria": (
                plan.completion_criteria
            ),
            "sources": source_summaries,
            "previous_gaps": state.get(
                "evidence_gaps", []
            ),
        }

        evaluation = await evaluator.ainvoke(
            [
                SystemMessage(
                    content=(
                        "You are an expert research evidence evaluator.\n\n"
                        
                        "Evaluate the quality, relevance, reliability, "
                        "and sufficiency of the research evidence.\n\n"
                        
                        "IMPORTANT SCORING RULES:\n"
                        "- quality_score MUST be a decimal between 0.0 and 1.0.\n"
                        "- Never return a percentage or a score between 0 and 100.\n"
                        "- 0.0 means extremely poor evidence.\n"
                        "- 0.5 means moderate evidence.\n"
                        "- 0.8 means strong evidence.\n"
                        "- 1.0 means excellent evidence.\n"
                        "- For example, 95 percent MUST be returned as 0.95.\n\n"

                        "Return the evaluation using the required JSON schema."
                        "Evaluate research evidence. "
                        "Assess relevance, completeness, "
                        "source diversity, and direct support. "
                        "Do not treat source quantity alone "
                        "as sufficient evidence. "
                        "Return structured output."
                    )
                ),
                HumanMessage(
                    content=json.dumps(
                        prompt,
                        ensure_ascii=False,
                    )
                ),
            ]
        )

        evaluation = EvidenceEvaluation.model_validate(
            evaluation
        )

        completed = set(
            state.get("completed_queries", [])
        )

        follow_up = [
            query
            for query in evaluation.follow_up_queries
            if query not in completed
        ]

        return {
            "evidence_sufficient": (
                evaluation.sufficient
            ),
            "evidence_gaps": (
                evaluation.evidence_gaps
            ),
            "pending_queries": follow_up,
        }

    async def synthesize(
        self,
        state: ResearchState,
    ) -> dict:

        sources = state.get("sources", [])

        if not sources:
            raise RuntimeError(
                "Research ended without usable evidence"
            )

        report = await self.service.synthesize(
            state["request"],
            state["plan"],
            sources,
        )

        return {
            "report": report,
        }

    async def verify_citations(
        self,
        state: ResearchState,
    ) -> dict:

        report: ResearchReport = state["report"]

        sources = state.get("sources", [])

        known_ids = {
            source.source_id
            for source in sources
        }

        cited_ids = set(
            CITATION_PATTERN.findall(
                report.report_markdown
            )
        )

        invalid_ids = cited_ids - known_ids

        errors = []

        if invalid_ids:
            errors.append(
                "Unknown citation IDs: "
                + ", ".join(sorted(invalid_ids))
            )

        if not cited_ids:
            errors.append(
                "The report contains no source citations."
            )

        return {
            "citation_valid": not errors,
            "citation_errors": errors,
        }