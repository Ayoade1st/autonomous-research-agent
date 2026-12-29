import asyncio
import textwrap
from collections.abc import Sequence
from urllib.parse import urlparse

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from research_agent.config import Settings
from research_agent.models import (
    Citation,
    ResearchReport,
    ResearchRequest,
    SearchPlan,
    SourceDocument,
)
from research_agent.prompts import (
    PLANNER_SYSTEM_PROMPT,
    SYNTHESIS_SYSTEM_PROMPT,
)
from research_agent.search import TavilySearchProvider, deduplicate_sources


class ResearchService:
    def __init__(self, *, settings: Settings, model: BaseChatModel, search_provider: TavilySearchProvider,) -> None:
        self._settings = settings
        self._model = model
        self._search_provider = search_provider

    async def create_plan(self, request: ResearchRequest) -> SearchPlan:
        planner = self._model.with_structured_output(SearchPlan)

        prompt = f"""
Research topic:
{request.topic}

Objective:
{request.objective or request.topic}

Depth:
{request.depth.value}

Date range:
{request.date_range or "No explicit date restriction"}

Required domains:
{", ".join(request.required_domains) or "None"}

Excluded domains:
{", ".join(request.excluded_domains) or "None"}

Create no more than {self._settings.research_max_queries} queries.
""".strip()

        plan = await planner.ainvoke(
            [
                SystemMessage(content=PLANNER_SYSTEM_PROMPT),
                HumanMessage(content=prompt),
            ]
        )

        return SearchPlan.model_validate(plan)

    async def collect_sources(
        self,
        plan: SearchPlan,
    ) -> list[SourceDocument]:
        queries = plan.queries[: self._settings.research_max_queries]

        batches = await asyncio.gather(
            *(self._search_provider.search(query) for query in queries),
            return_exceptions=True,
        )

        collected: list[SourceDocument] = []

        for batch in batches:
            if isinstance(batch, Exception):
                continue
            collected.extend(batch)

        return deduplicate_sources(collected)

    @staticmethod
    def _format_evidence(
        sources: Sequence[SourceDocument],
    ) -> str:
        blocks: list[str] = []

        for source in sources:
            content = source.content[:8_000]

            blocks.append(
                "\n".join(
                    [
                        f"SOURCE_ID: {source.source_id}",
                        f"TITLE: {source.title}",
                        f"URL: {source.url}",
                        f"PUBLISHED_AT: {source.published_at or 'unknown'}",
                        "CONTENT:",
                        content,
                    ]
                )
            )

        return "\n\n---\n\n".join(blocks)

    async def synthesize(
        self,
        request: ResearchRequest,
        plan: SearchPlan,
        sources: Sequence[SourceDocument],
    ) -> ResearchReport:
        if not sources:
            raise RuntimeError("No usable sources were retrieved")

        evidence = self._format_evidence(sources)

        prompt = f"""
RESEARCH REQUEST
Topic: {request.topic}
Objective: {request.objective or request.topic}

EXPECTED SECTIONS
{chr(10).join(f"- {section}" for section in plan.expected_sections)}

COMPLETION CRITERIA
{chr(10).join(f"- {criterion}" for criterion in plan.completion_criteria)}

EVIDENCE
{evidence}

Write:
1. An executive summary.
2. A structured analytical report.
3. A limitations section.
4. Inline citations in [source_id] form.
""".strip()

        response = await self._model.ainvoke(
            [
                SystemMessage(content=SYNTHESIS_SYSTEM_PROMPT),
                HumanMessage(content=prompt),
            ]
        )

        report_text = str(response.content)

        citations = [
            Citation(
                source_id=source.source_id,
                title=source.title,
                url=source.url,
            )
            for source in sources
            if f"[{source.source_id}]" in report_text
        ]

        report = ResearchReport(
            title=f"Research report: {request.topic}",
            executive_summary=_extract_executive_summary(report_text),
            report_markdown=report_text,
            limitations=[],
            citations=citations,
        )
        report.report_markdown = (
            report.report_markdown.rstrip()
            + "\n\n"
            + render_references(report)
            + "\n"
        )
        return report

    async def run(self, request: ResearchRequest) -> ResearchReport:
        plan = await self.create_plan(request)
        sources = await self.collect_sources(plan)
        coverage = assess_source_coverage(sources)
        if not coverage["meets_diversity_target"]:
            print(
                "Warning: Limited source diversity. "
                "Further research is recommended."
            )
        return await self.synthesize(request, plan, sources)


def assess_source_coverage(sources: Sequence[SourceDocument]) -> dict[str, int | bool]:
    unique_domains = {
        hostname
        for source in sources
        if (hostname := urlparse(str(source.url)).hostname) is not None
    }
    return {
        "total_sources": len(sources),
        "unique_domains": len(unique_domains),
        "meets_diversity_target": len(unique_domains) >= 3,
    }


def render_references(report: ResearchReport) -> str:
    lines = ["## References", ""]
    for citation in report.citations:
        lines.append(
            f"- {citation.title} ({citation.url}) "
            f"`[{citation.source_id}]`"
        )
    return "\n".join(lines)


def _extract_executive_summary(report: str) -> str:
    normalized = report.strip()

    if not normalized:
        return "No executive summary was generated."

    paragraphs = [
        paragraph.strip()
        for paragraph in normalized.split("\n\n")
        if paragraph.strip()
    ]

    return paragraphs[0][:2_000]



# import asyncio
# import textwrap
# from collections.abc import Sequence

# from langchain_core.language_models.chat_models import BaseChatModel
# from langchain_core.messages import HumanMessage, SystemMessage

# from research_agent.config import Settings
# from research_agent.models import (
#     Citation,
#     ResearchReport,
#     ResearchRequest,
#     SearchPlan,
#     SourceDocument,
# )
# from research_agent.prompts import (
#     PLANNER_SYSTEM_PROMPT,
#     SYNTHESIS_SYSTEM_PROMPT,
# )
# from research_agent.search import TavilySearchProvider, deduplicate_sources


# class ResearchService:
#     def __init__(
#         self,
#         *,
#         settings: Settings,
#         model: BaseChatModel,
#         search_provider: TavilySearchProvider,
#     ) -> None:
#         self._settings = settings
#         self._model = model
#         self._search_provider = search_provider

#     async def create_plan(self, request: ResearchRequest) -> SearchPlan:
#         planner = self._model.with_structured_output(SearchPlan)

#         prompt = f"""
# Research topic:
# {request.topic}

# Objective:
# {request.objective or request.topic}

# Depth:
# {request.depth.value}

# Date range:
# {request.date_range or "No explicit date restriction"}

# Required domains:
# {", ".join(request.required_domains) or "None"}

# Excluded domains:
# {", ".join(request.excluded_domains) or "None"}

# Create no more than {self._settings.research_max_queries} queries.
# """.strip()

#         plan = await planner.ainvoke(
#             [
#                 SystemMessage(content=PLANNER_SYSTEM_PROMPT),
#                 HumanMessage(content=prompt),
#             ]
#         )

#         return SearchPlan.model_validate(plan)

#     async def collect_sources(
#         self,
#         plan: SearchPlan,
#     ) -> list[SourceDocument]:
#         queries = plan.queries[: self._settings.research_max_queries]

#         batches = await asyncio.gather(
#             *(self._search_provider.search(query) for query in queries),
#             return_exceptions=True,
#         )

#         collected: list[SourceDocument] = []

#         for batch in batches:
#             if isinstance(batch, Exception):
#                 continue
#             collected.extend(batch)

#         return deduplicate_sources(collected)

#     @staticmethod
#     def _format_evidence(
#         sources: Sequence[SourceDocument],
#     ) -> str:
#         blocks: list[str] = []

#         for source in sources:
#             content = source.content[:8_000]

#             blocks.append(
#                 "\n".join(
#                     [
#                         f"SOURCE_ID: {source.source_id}",
#                         f"TITLE: {source.title}",
#                         f"URL: {source.url}",
#                         f"PUBLISHED_AT: {source.published_at or 'unknown'}",
#                         "CONTENT:",
#                         content,
#                     ]
#                 )
#             )

#         return "\n\n---\n\n".join(blocks)

#     async def synthesize(
#         self,
#         request: ResearchRequest,
#         plan: SearchPlan,
#         sources: Sequence[SourceDocument],
#     ) -> ResearchReport:
#         if not sources:
#             raise RuntimeError("No usable sources were retrieved")

#         evidence = self._format_evidence(sources)

#         prompt = f"""
# RESEARCH REQUEST
# Topic: {request.topic}
# Objective: {request.objective or request.topic}

# EXPECTED SECTIONS
# {chr(10).join(f"- {section}" for section in plan.expected_sections)}

# COMPLETION CRITERIA
# {chr(10).join(f"- {criterion}" for criterion in plan.completion_criteria)}

# EVIDENCE
# {evidence}

# Write:
# 1. An executive summary.
# 2. A structured analytical report.
# 3. A limitations section.
# 4. Inline citations in [source_id] form.
# """.strip()

#         response = await self._model.ainvoke(
#             [
#                 SystemMessage(content=SYNTHESIS_SYSTEM_PROMPT),
#                 HumanMessage(content=prompt),
#             ]
#         )

#         report_text = str(response.content)

#         citations = [
#             Citation(
#                 source_id=source.source_id,
#                 title=source.title,
#                 url=source.url,
#             )
#             for source in sources
#             if f"[{source.source_id}]" in report_text
#         ]

#         report = ResearchReport(
#             title=f"Research report: {request.topic}",
#             executive_summary=_extract_executive_summary(report_text),
#             report_markdown=report_text,
#             limitations=[],
#             citations=citations,
#         )
#         references = render_references(report)
#         report.report_markdown = (
#             report.report_markdown.rstrip()
#             + "\n\n"
#             + references
#             + "\n"
#         )
#         return report

#     async def run(self, request: ResearchRequest) -> ResearchReport:
#         plan = await self.create_plan(request)
#         sources = await self.collect_sources(plan)
#         return await self.synthesize(request, plan, sources)


# def render_references(report: ResearchReport) -> str:
#     lines = ["## References", ""]

#     for citation in report.citations:
#         lines.append(
#             f"- {citation.title} ({citation.url}) "
#             f"`[{citation.source_id}]`"
#         )

#     return "\n".join(lines)


# def _extract_executive_summary(report: str) -> str:
#     normalized = report.strip()

#     if not normalized:
#         return "No executive summary was generated."

#     paragraphs = [
#         paragraph.strip()
#         for paragraph in normalized.split("\n\n")
#         if paragraph.strip()
#     ]

#     return paragraphs[0][:2_000]







# import asyncio
# from collections.abc import Sequence

# from langchain_core.language_models.chat_models import BaseChatModel
# from langchain_core.messages import HumanMessage, SystemMessage

# from research_agent.config import Settings
# from research_agent.models import (
#     Citation,
#     ResearchReport,
#     ResearchRequest,
#     SearchPlan,
#     SourceDocument,
# )
# from research_agent.prompts import (
#     PLANNER_SYSTEM_PROMPT,
#     SYNTHESIS_SYSTEM_PROMPT,
# )
# from research_agent.search import TavilySearchProvider, deduplicate_sources


# class ResearchService:
#     def __init__(
#         self,
#         *,
#         settings: Settings,
#         model: BaseChatModel,
#         search_provider: TavilySearchProvider,
#     ) -> None:
#         self._settings = settings
#         self._model = model
#         self._search_provider = search_provider

#     async def create_plan(self, request: ResearchRequest) -> SearchPlan:
#         planner = self._model.with_structured_output(SearchPlan)

#         prompt = f"""
# Research topic:
# {request.topic}

# Objective:
# {request.objective or request.topic}

# Depth:
# {request.depth.value}

# Date range:
# {request.date_range or "No explicit date restriction"}

# Required domains:
# {", ".join(request.required_domains) or "None"}

# Excluded domains:
# {", ".join(request.excluded_domains) or "None"}

# Create no more than {self._settings.research_max_queries} queries.
# """.strip()

#         plan = await planner.ainvoke(
#             [
#                 SystemMessage(content=PLANNER_SYSTEM_PROMPT),
#                 HumanMessage(content=prompt),
#             ]
#         )

#         return SearchPlan.model_validate(plan)

#     async def collect_sources(
#         self,
#         plan: SearchPlan,
#     ) -> listqueries = plan.queries[: self._settings.research_max_queries]

#         batches = await asyncio.gather(
#             *(self._search_provider.search(query) for query in queries),
#             return_exceptions=True,
#         )

#         collected: list[SourceDocument] = []

#         for batch in batches:
#             if isinstance(batch, Exception):
#                 continue
#             collected.extend(batch)

#         return deduplicate_sources(collected)

#     @staticmethod
#     def _format_evidence(
#         sources: Sequence[SourceDocument],
#     ) -> str:
#         blocks: list[str] = []

#         for source in sources:
#             content = source.content[:8_000]

#             blocks.append(
#                 "\n".join(
#                     [
#                         f"SOURCE_ID: {source.source_id}",
#                         f"TITLE: {source.title}",
#                         f"URL: {source.url}",
#                         f"PUBLISHED_AT: {source.published_at or 'unknown'}",
#                         "CONTENT:",
#                         content,
#                     ]
#                 )
#             )

#         return "\n\n---\n\n".join(blocks)

#     async def synthesize(
#         self,
#         request: ResearchRequest,
#         plan: SearchPlan,
#         sources: Sequence[SourceDocument],
#     ) -> ResearchReport:
#         if not sources:
#             raise RuntimeError("No usable sources were retrieved")

#         evidence = self._format_evidence(sources)

#         prompt = f"""
# RESEARCH REQUEST
# Topic: {request.topic}
# Objective: {request.objective or request.topic}

# EXPECTED SECTIONS
# {chr(10).join(f"- {section}" for section in plan.expected_sections)}

# COMPLETION CRITERIA
# {chr(10).join(f"- {criterion}" for criterion in plan.completion_criteria)}

# EVIDENCE
# {evidence}

# Write:
# 1. An executive summary.
# 2. A structured analytical report.
# 3. A limitations section.
# 4. Inline citations in [source_id] form.
# """.strip()

#         response = await self._model.ainvoke(
#             [
#                 SystemMessage(content=SYNTHESIS_SYSTEM_PROMPT),
#                 HumanMessage(content=prompt),
#             ]
#         )

#         report_text = str(response.content)

#         citations = [
#             Citation(
#                 source_id=source.source_id,
#                 title=source.title,
#                 url=source.url,
#             )
#             for source in sources
#             if f"[{source.source_id}]" in report_text
#         ]

#         return ResearchReport(
#             title=f"Research report: {request.topic}",
#             executive_summary=_extract_executive_summary(report_text),
#             report_markdown=report_text,
#             limitations=[],
#             citations=citations,
#         )

#     async def run(self, request: ResearchRequest) -> ResearchReport:
#         plan = await self.create_plan(request)
#         sources = await self.collect_sources(plan)
#         return await self.synthesize(request, plan, sources)


# def _extract_executive_summary(report: str) -> str:
#     normalized = report.strip()

#     if not normalized:
#         return "No executive summary was generated."

#     paragraphs = [
#         paragraph.strip()
#         for paragraph in normalized.split("\n\n")
#         if paragraph.strip()
#     ]

#     return paragraphs[0][:2_000]