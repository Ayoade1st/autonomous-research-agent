from pathlib import Path
from uuid import uuid4

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from research_agent.config import get_settings
from research_agent.graph.builder import build_research_graph
from research_agent.llm import build_chat_model
from research_agent.models import ResearchRequest
from research_agent.search import TavilySearchProvider
from research_agent.service import ResearchService


def create_service():
    settings = get_settings()
    return ResearchService(
        settings=settings,
        model=build_chat_model(settings),
        search_provider=TavilySearchProvider(settings),
    )


async def run_graph_research(
    topic: str,
    objective: str | None = None,
    thread_id: str | None = None,
    checkpoint_path: str = "research_checkpoints.sqlite",
    max_iterations: int = 3,
    max_search_queries: int = 12,
):
    if not (1 <= max_iterations <= 10 and 1 <= max_search_queries <= 100):
        raise ValueError("Invalid research budget")
    request = ResearchRequest(topic=topic, objective=objective)
    run_id = thread_id or str(uuid4())
    Path(checkpoint_path).parent.mkdir(parents=True, exist_ok=True)
    async with AsyncSqliteSaver.from_conn_string(checkpoint_path) as saver:
        graph = build_research_graph(create_service(), checkpointer=saver)
        config = {"configurable": {"thread_id": run_id}, "recursion_limit": 50}
        # A new task must not silently overwrite an existing checkpoint thread.
        previous = await graph.aget_state(config)
        if previous.values:
            raise ValueError(f"Thread {run_id} already exists; choose a new thread ID")
        result = await graph.ainvoke({
            "request": request.model_dump(mode="json"),
            "max_iterations": max_iterations,
            "max_search_queries": max_search_queries,
        }, config=config)
        return {"thread_id": run_id, "result": result}


async def inspect_thread(thread_id: str, checkpoint_path: str = "research_checkpoints.sqlite"):
    if not Path(checkpoint_path).exists():
        raise FileNotFoundError(checkpoint_path)
    async with AsyncSqliteSaver.from_conn_string(checkpoint_path) as saver:
        graph = build_research_graph(create_service(), checkpointer=saver)
        snapshot = await graph.aget_state({"configurable": {"thread_id": thread_id}})
        return {"values": snapshot.values, "next": list(snapshot.next)}
