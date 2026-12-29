from research_agent.graph.state import ResearchState
def route_after_evaluation(
    state: ResearchState,
) -> str:

    if state.get("evidence_sufficient", False):
        return "synthesize"

    iteration = state.get("iteration", 0)

    max_iterations = state.get(
        "max_iterations", 3
    )

    if iteration >= max_iterations:
        return "synthesize"

    completed = state.get(
        "completed_queries", []
    )

    max_queries = state.get(
        "max_search_queries", 12
    )

    if len(completed) >= max_queries:
        return "synthesize"

    pending = state.get(
        "pending_queries", []
    )

    if not pending:
        return "synthesize"

    return "search_sources"

async def stream_graph_research(
    graph,
    initial_state,
    config,
):

    async for event in graph.astream(
        initial_state,
        config=config,
        stream_mode="updates",
    ):
        for node_name, update in event.items():
            yield {
                "node": node_name,
                "update": update,
            }