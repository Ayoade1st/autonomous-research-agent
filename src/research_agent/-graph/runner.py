from uuid import uuid4

from langgraph.checkpoint.sqlite.aio import (
    AsyncSqliteSaver,
)

from research_agent.config import get_settings
from research_agent.llm import build_chat_model
from research_agent.models import ResearchRequest
from research_agent.search import TavilySearchProvider
from research_agent.service import ResearchService

from research_agent.graph.builder import (
    build_research_graph,
)


async def run_graph_research(
    topic: str,
    objective: str | None = None,
    thread_id: str | None = None,
):

    settings = get_settings()

    model = build_chat_model(settings)

    search_provider = TavilySearchProvider(
        settings
    )

    service = ResearchService(
        settings=settings,
        model=model,
        search_provider=search_provider,
    )

    request = ResearchRequest(
        topic=topic,
        objective=objective,
    )

    execution_id = thread_id or str(uuid4())

    async with AsyncSqliteSaver.from_conn_string(
        "research_checkpoints.sqlite"
    ) as checkpointer:

        graph = build_research_graph(
            service,
            checkpointer=None,
        )

        initial_state = {
            "request": request,
            "max_iterations": 3,
            "max_search_queries": 12,
        }

        config = {
            "configurable": {
                "thread_id": execution_id,
            },
            "recursion_limit": 30,
        }

        result = await graph.ainvoke(
            initial_state,
            config=config,
        )

        return {
            "thread_id": execution_id,
            "result": result,
        }