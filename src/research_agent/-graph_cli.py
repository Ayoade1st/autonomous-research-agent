import asyncio
from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown

from research_agent.graph.runner import (
    run_graph_research,
)


app = typer.Typer()
console = Console()


@app.command()
def research(
    topic: str,
    objective: str = "",
    output: Path = Path("graph-report.md"),
):

    async def execute():

        response = await run_graph_research(
            topic=topic,
            objective=objective or None,
        )

        result = response["result"]

        report = result["report"]

        output.write_text(
            report.report_markdown,
            encoding="utf-8",
        )

        console.print(
            Markdown(report.report_markdown)
        )

        console.print(
            f"\nThread ID: {response['thread_id']}"
        )

        console.print(
            f"Iterations: {result['iteration']}"
        )

        console.print(
            f"Sources: {len(result['sources'])}"
        )

        console.print(
            f"Citations valid: "
            f"{result['citation_valid']}"
        )

        console.print(
            f"Report saved: {output}"
        )

    asyncio.run(execute())


if __name__ == "__main__":
    app()