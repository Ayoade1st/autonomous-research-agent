import asyncio
import json
from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown
from research_agent.graph.runner import inspect_thread, run_graph_research

app = typer.Typer(help="LangGraph research workflow")
console = Console()


@app.command()
def research(
    topic: str = typer.Argument(...),
    objective: str = typer.Option("", "--objective"),
    output: Path = typer.Option(Path("graph-report.md"), "--output"),
    json_output: Path | None = typer.Option(None, "--json-output"),
    max_iterations: int = typer.Option(3, "--max-iterations"),
    max_search_queries: int = typer.Option(12, "--max-search-queries"),
):
    async def execute():
        response = await run_graph_research(
            topic, objective or None,
            max_iterations=max_iterations,
            max_search_queries=max_search_queries,
        )
        state = response["result"]
        console.print(f"Thread ID: {response['thread_id']}")
        console.print(f"Iterations: {state.get('iteration', 0)}")
        console.print(f"Sources: {len(state.get('sources', []))}")
        console.print(f"Status: {state.get('status')}")
        for error in state.get("errors", []) + state.get("citation_errors", []):
            console.print(f"[yellow]{error}[/yellow]")
        report = state.get("report")
        if not report:
            raise typer.Exit(1)
        verified_ids = state.get("citation_valid", False)
        destination = output if verified_ids else output.with_name(output.stem + "-unverified" + output.suffix)
        destination.write_text(report["report_markdown"], encoding="utf-8")
        console.print(Markdown(report["report_markdown"]))
        console.print(f"Saved: {destination}")
        if json_output:
            json_destination = json_output if verified_ids else json_output.with_name(json_output.stem + "-unverified" + json_output.suffix)
            json_destination.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
            console.print(f"Saved: {json_destination}")
        if not verified_ids:
            raise typer.Exit(2)

    asyncio.run(execute())


def inspect(thread_id: str, checkpoint_path: str = "research_checkpoints.sqlite"):
    async def execute():
        result = await inspect_thread(thread_id, checkpoint_path)
        console.print(json.dumps({
            "next": result["next"],
            "status": result["values"].get("status"),
            "iteration": result["values"].get("iteration"),
        }, indent=2))
    asyncio.run(execute())


if __name__ == "__main__":
    app()
