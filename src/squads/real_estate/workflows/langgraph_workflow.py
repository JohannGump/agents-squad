"""LangGraph workflow for the real estate squad.

This module is OPTIONAL. It requires ``langgraph`` to be installed.
The framework core does not depend on LangGraph.

This is a standalone alternative to ``RealEstateSquad.run()``.
Use it when you need direct access to the compiled graph.
"""

from __future__ import annotations

from typing import Any

from core.agents.schemas import AgentContext, AgentTask
from squads.real_estate.squad import RealEstateSquad

try:
    from langgraph.graph import END, StateGraph
    from typing_extensions import NotRequired, Required, TypedDict
except ImportError:  # pragma: no cover
    msg = (
        "langgraph is not installed. "
        "Install it with: pip install langgraph"
    )
    raise ImportError(msg)


class GraphState(TypedDict):
    task_id: Required[str]
    objective: Required[str]
    criteria: Required[dict[str, Any]]
    listings: NotRequired[list[dict[str, Any]]]
    scores: NotRequired[list[dict[str, Any]]]
    report: NotRequired[dict[str, Any]]
    error: NotRequired[str]


def build_real_estate_graph(squad: RealEstateSquad) -> Any:
    async def scraper_node(state: GraphState) -> dict[str, Any]:
        task = AgentTask(
            task_id=state["task_id"],
            objective=state["objective"],
            input_data=state["criteria"],
        )
        context = AgentContext()
        try:
            result = await squad._scraper.run(task, context)
        except Exception as exc:
            return {"error": str(exc), "listings": []}

        if result.status == "failed":
            return {"error": result.error or "scraper failed", "listings": []}

        return {"listings": result.output.get("listings", [])}

    async def analyzer_node(state: GraphState) -> dict[str, Any]:
        task = AgentTask(
            task_id=state["task_id"],
            objective="Analyze listings",
            input_data={"listings": state.get("listings", [])},
        )
        context = AgentContext()
        try:
            result = await squad._analyzer.run(task, context)
        except Exception as exc:
            return {"error": str(exc), "scores": []}

        if result.status == "failed":
            return {"error": result.error or "analyzer failed", "scores": []}

        return {"scores": result.output.get("scores", [])}

    async def reporter_node(state: GraphState) -> dict[str, Any]:
        task = AgentTask(
            task_id=state["task_id"],
            objective="Generate report",
            input_data={
                "criteria": state["criteria"],
                "listings": state.get("listings", []),
                "scores": state.get("scores", []),
            },
        )
        context = AgentContext()
        try:
            result = await squad._reporter.run(task, context)
        except Exception as exc:
            return {"error": str(exc), "report": {}}

        if result.status == "failed":
            return {"error": result.error or "reporter failed", "report": {}}

        return {"report": result.output}

    def route_after_scraper(state: GraphState) -> str:
        if state.get("error"):
            return END
        return "analyzer"

    def route_after_analyzer(state: GraphState) -> str:
        if state.get("error"):
            return END
        return "reporter"

    def route_after_reporter(state: GraphState) -> str:
        return END

    workflow = StateGraph(GraphState)

    workflow.add_node("scraper", scraper_node)
    workflow.add_node("analyzer", analyzer_node)
    workflow.add_node("reporter", reporter_node)

    workflow.set_entry_point("scraper")
    workflow.add_conditional_edges("scraper", route_after_scraper)
    workflow.add_conditional_edges("analyzer", route_after_analyzer)
    workflow.add_conditional_edges("reporter", route_after_reporter)

    return workflow.compile()
