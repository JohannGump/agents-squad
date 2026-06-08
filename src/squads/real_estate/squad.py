from __future__ import annotations

from typing import TYPE_CHECKING, Any

from core.agents.schemas import AgentContext, AgentResult, AgentTask
from core.squads.base import BaseSquad
from core.tools.registry import ToolRegistry
from squads.real_estate.agents.analyzer import RealEstateAnalyzerAgent
from squads.real_estate.agents.reporter import RealEstateReportAgent
from squads.real_estate.agents.scraper import RealEstateScraperAgent
from squads.real_estate.tools.search_listings_tool import (
    SearchRealEstateListingsTool,
)

if TYPE_CHECKING:
    from core.memory.base import MemoryProvider
    from core.models.base import BaseLLMClient
    from core.skills.registry import SkillRegistry
    from providers.scraping.base import BaseScraperProvider

try:
    from langgraph.graph import END, StateGraph
    from typing_extensions import NotRequired, Required, TypedDict
except ImportError:  # pragma: no cover
    msg = (
        "RealEstateSquad requires langgraph. "
        "Install it with: pip install langgraph"
    )
    raise ImportError(msg)


class _GraphState(TypedDict):
    task_id: Required[str]
    objective: Required[str]
    criteria: Required[dict[str, Any]]
    listings: NotRequired[list[dict[str, Any]]]
    scores: NotRequired[list[dict[str, Any]]]
    report: NotRequired[dict[str, Any]]
    error: NotRequired[str]


class RealEstateSquad(BaseSquad):
    def __init__(
        self,
        llm_client: BaseLLMClient,
        memory_provider: MemoryProvider,
        scraper_provider: BaseScraperProvider,
        tool_registry: ToolRegistry | None = None,
        skill_registry: SkillRegistry | None = None,
    ) -> None:
        super().__init__(
            name="real_estate_squad",
            description="Squad that scrapes, analyzes, and reports on real estate listings",
        )

        self._tool_registry = tool_registry or ToolRegistry()
        if not self._tool_registry.exists("search_real_estate_listings"):
            search_tool = SearchRealEstateListingsTool(
                scraper_provider=scraper_provider,
            )
            self._tool_registry.register(search_tool)

        self._scraper = RealEstateScraperAgent(
            llm_client=llm_client,
            memory_provider=memory_provider,
            tool_registry=self._tool_registry,
            skill_registry=skill_registry,
        )
        self._analyzer = RealEstateAnalyzerAgent(
            llm_client=llm_client,
            memory_provider=memory_provider,
            skill_registry=skill_registry,
        )
        self._reporter = RealEstateReportAgent(
            llm_client=llm_client,
            memory_provider=memory_provider,
            skill_registry=skill_registry,
        )

        self.register_agent(self._scraper)
        self.register_agent(self._analyzer)
        self.register_agent(self._reporter)

        self._graph = self._build_graph()

    def _build_graph(self) -> Any:
        agent_scraper = self._scraper
        agent_analyzer = self._analyzer
        agent_reporter = self._reporter

        async def scraper_node(state: _GraphState) -> dict[str, Any]:
            task = AgentTask(
                task_id=state["task_id"],
                objective=state["objective"],
                input_data=state["criteria"],
            )
            context = AgentContext()
            try:
                result = await agent_scraper.run(task, context)
            except Exception as exc:
                return {"error": str(exc), "listings": []}

            if result.status == "failed":
                return {"error": result.error or "scraper failed", "listings": []}

            return {"listings": result.output.get("listings", [])}

        async def analyzer_node(state: _GraphState) -> dict[str, Any]:
            task = AgentTask(
                task_id=state["task_id"],
                objective="Analyze listings",
                input_data={"listings": state.get("listings", [])},
            )
            context = AgentContext()
            try:
                result = await agent_analyzer.run(task, context)
            except Exception as exc:
                return {"error": str(exc), "scores": []}

            if result.status == "failed":
                return {"error": result.error or "analyzer failed", "scores": []}

            return {"scores": result.output.get("scores", [])}

        async def reporter_node(state: _GraphState) -> dict[str, Any]:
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
                result = await agent_reporter.run(task, context)
            except Exception as exc:
                return {"error": str(exc), "report": {}}

            if result.status == "failed":
                return {"error": result.error or "reporter failed", "report": {}}

            return {"report": result.output}

        def route_after_scraper(state: _GraphState) -> str:
            if state.get("error"):
                return END
            return "analyzer"

        def route_after_analyzer(state: _GraphState) -> str:
            if state.get("error"):
                return END
            return "reporter"

        def route_after_reporter(state: _GraphState) -> str:
            return END

        workflow = StateGraph(_GraphState)

        workflow.add_node("scraper", scraper_node)
        workflow.add_node("analyzer", analyzer_node)
        workflow.add_node("reporter", reporter_node)

        workflow.set_entry_point("scraper")
        workflow.add_conditional_edges("scraper", route_after_scraper)
        workflow.add_conditional_edges("analyzer", route_after_analyzer)
        workflow.add_conditional_edges("reporter", route_after_reporter)

        return workflow.compile()

    async def run(self, initial_task: AgentTask) -> AgentResult:
        initial_state: _GraphState = {
            "task_id": initial_task.task_id,
            "objective": initial_task.objective,
            "criteria": initial_task.input_data,
        }

        final_state = await self._graph.ainvoke(initial_state)

        if final_state.get("error"):
            return AgentResult(
                task_id=initial_task.task_id,
                agent_name=self.name,
                status="failed",
                output={},
                error=final_state["error"],
            )

        return AgentResult(
            task_id=initial_task.task_id,
            agent_name=self.name,
            status="success",
            output=final_state.get("report", {}),
        )
