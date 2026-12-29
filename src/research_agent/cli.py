import asyncio
import json
from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown

from research_agent.config import get_settings
from research_agent.llm import build_chat_model
from research_agent.models import ResearchDepth, ResearchRequest
from research_agent.search import TavilySearchProvider
from research_agent.service import ResearchService


app = typer.Typer(no_args_is_help=True)
console = Console()


@app.command()
def research(
    topic: str = typer.Argument(..., help="Research topic"),
    objective: str | None = typer.Option(
        None,
        "--objective",
        "-o",
        help="Specific research objective",
    ),
    depth: ResearchDepth = typer.Option(
        ResearchDepth.STANDARD,
        "--depth",
    ),
    output: Path = typer.Option(
        Path("research-report.md"),
        "--output",
    ),
    json_output: Path | None = typer.Option(
        None,
        "--json-output",
    ),
) -> None:
    async def execute() -> None:
        settings = get_settings()
        model = build_chat_model(settings)
        search_provider = TavilySearchProvider(settings)

        service = ResearchService(
            settings=settings,
            model=model,
            search_provider=search_provider,
        )

        request = ResearchRequest(
            topic=topic,
            objective=objective,
            depth=depth,
        )

        with console.status("Running research workflow..."):
            report = await service.run(request)

        output.write_text(report.report_markdown, encoding="utf-8")
        console.print(Markdown(report.report_markdown))
        console.print(f"\nSaved Markdown report to: {output}")

        if json_output:
            json_output.write_text(
                json.dumps(
                    report.model_dump(mode="json"),
                    indent=2,
                ),
                encoding="utf-8",
            )
            console.print(f"Saved JSON report to: {json_output}")

    asyncio.run(execute())


if __name__ == "__main__":
    app()