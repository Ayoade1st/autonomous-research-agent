from langgraph.graph import (
    StateGraph,
    START,
    END,
)

from research_agent.graph.state import ResearchState
from research_agent.graph.nodes import ResearchNodes
from research_agent.graph.routing import route_after_evaluation


def build_research_graph(
    service,
    checkpointer=None,
):
    nodes = ResearchNodes(service)

    graph = StateGraph(ResearchState)

    # Register nodes
    graph.add_node(
        "validate_request",
        nodes.validate_request,
    )

    graph.add_node(
        "create_plan",
        nodes.create_plan,
    )

    graph.add_node(
        "generate_queries",
        nodes.generate_queries,
    )

    graph.add_node(
        "search_sources",
        nodes.search_sources,
    )

    graph.add_node(
        "evaluate_evidence",
        nodes.evaluate_evidence,
    )

    graph.add_node(
        "synthesize",
        nodes.synthesize,
    )

    graph.add_node(
        "verify_citations",
        nodes.verify_citations,
    )

    # Failure-handling node
    graph.add_node(
        "research_failed",
        nodes.research_failed,
    )

    # Entry point
    graph.add_edge(
        START,
        "validate_request",
    )

    # Main research workflow
    graph.add_edge(
        "validate_request",
        "create_plan",
    )

    graph.add_edge(
        "create_plan",
        "generate_queries",
    )

    graph.add_edge(
        "generate_queries",
        "search_sources",
    )

    graph.add_edge(
        "search_sources",
        "evaluate_evidence",
    )

    # Conditional routing
    graph.add_conditional_edges(
        "evaluate_evidence",
        route_after_evaluation,
        {
            "search_sources": "search_sources",
            "synthesize": "synthesize",
            "research_failed": "research_failed",
        },
    )

    # Successful research path
    graph.add_edge(
        "synthesize",
        "verify_citations",
    )

    graph.add_edge(
        "verify_citations",
        END,
    )

    # Failed research path
    graph.add_edge(
        "research_failed",
        END,
    )

    # Compile graph
    return graph.compile(
        checkpointer=checkpointer,
    )