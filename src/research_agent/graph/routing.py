from research_agent.graph.state import ResearchState


def route_after_evaluation(state: ResearchState) -> str:
    if state.get("evidence_sufficient") and state.get("sources"):
        return "synthesize"
    can_retry = (
        state.get("iteration", 0) < state.get("max_iterations", 3)
        and len(state.get("completed_queries", [])) < state.get("max_search_queries", 12)
        and bool(state.get("pending_queries"))
    )
    if can_retry:
        return "search_sources"
    return "synthesize" if state.get("sources") else "research_failed"
