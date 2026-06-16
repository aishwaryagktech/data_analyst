"""
LangGraph state machine for the Data Analyst Agent.

Graph topology:
                     ┌──────────┐
    START ──────────►│supervisor│
                     └────┬─────┘
              next=END ◄──┤──► next=data_loader
                          ▼
                    ┌─────────────┐
                    │ data_loader │
                    └──────┬──────┘
                           ▼
                      ┌─────────┐  ◄── retry loop (max 3)
                      │ analyst │ ─────────────────────┐
                      └────┬────┘                      │
                           │ (error → retry)           │
                           ▼                           │
                     ┌──────────┐                      │
                     │ chart_gen│                      │
                     └────┬─────┘                      │
                          ▼                            │
                     ┌─────────┐                       │
                     │ narrator│◄──────────────────────┘
                     └────┬────┘
                          ▼
                         END
"""

from langgraph.graph import StateGraph, END

from .state import AgentState
from .nodes import supervisor, data_loader, analyst, chart_gen, narrator, route_analyst


def build_graph() -> StateGraph:
    workflow = StateGraph(AgentState)

    # ── register nodes ────────────────────────────────────────────────────
    workflow.add_node("supervisor", supervisor)
    workflow.add_node("data_loader", data_loader)
    workflow.add_node("analyst", analyst)
    workflow.add_node("chart_gen", chart_gen)
    workflow.add_node("narrator", narrator)

    # ── entry point ───────────────────────────────────────────────────────
    workflow.set_entry_point("supervisor")

    # ── supervisor routes to data_loader or END ───────────────────────────
    workflow.add_conditional_edges(
        "supervisor",
        lambda s: s["next"],
        {"data_loader": "data_loader", "END": END},
    )

    # ── linear: data_loader → analyst ─────────────────────────────────────
    workflow.add_edge("data_loader", "analyst")

    # ── analyst: retry on error, else proceed to chart_gen ───────────────
    workflow.add_conditional_edges(
        "analyst",
        route_analyst,
        {"analyst": "analyst", "chart_gen": "chart_gen"},
    )

    # ── chart_gen → narrator → END ────────────────────────────────────────
    workflow.add_edge("chart_gen", "narrator")
    workflow.add_edge("narrator", END)

    return workflow.compile()


# Singleton compiled graph – imported by app.py and tests
graph = build_graph()
