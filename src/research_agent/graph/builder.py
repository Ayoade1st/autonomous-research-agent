from langgraph.graph import END, START, StateGraph
from research_agent.graph.nodes import ResearchNodes
from research_agent.graph.routing import route_after_evaluation
from research_agent.graph.state import ResearchState


def build_research_graph(service, checkpointer=None):
    nodes = ResearchNodes(service)
    graph = StateGraph(ResearchState)
    for name in (
        "validate_request", "create_plan", "generate_queries",
        "search_sources", "evaluate_evidence", "synthesize",
        "verify_citations", "research_failed",
    ):
        graph.add_node(name, getattr(nodes, name))
    graph.add_edge(START, "validate_request")
    graph.add_edge("validate_request", "create_plan")
    graph.add_edge("create_plan", "generate_queries")
    graph.add_edge("generate_queries", "search_sources")
    graph.add_edge("search_sources", "evaluate_evidence")
    graph.add_conditional_edges("evaluate_evidence", route_after_evaluation, {
        "search_sources": "search_sources",
        "synthesize": "synthesize",
        "research_failed": "research_failed",
    })
    graph.add_edge("synthesize", "verify_citations")
    graph.add_edge("verify_citations", END)
    graph.add_edge("research_failed", END)
    return graph.compile(checkpointer=checkpointer)
