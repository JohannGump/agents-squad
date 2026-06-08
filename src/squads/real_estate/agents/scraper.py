from __future__ import annotations

from typing import TYPE_CHECKING, Any

from core.agents.base import BaseAgent
from core.agents.schemas import AgentContext, AgentResult, AgentTask
from squads.real_estate.schemas import RealEstateListing

if TYPE_CHECKING:
    from core.memory.base import MemoryProvider
    from core.models.base import BaseLLMClient
    from core.skills.registry import SkillRegistry
    from core.tools.registry import ToolRegistry


class RealEstateScraperAgent(BaseAgent):
    def __init__(
        self,
        llm_client: BaseLLMClient,
        memory_provider: MemoryProvider,
        tool_registry: ToolRegistry | None = None,
        skill_registry: SkillRegistry | None = None,
    ) -> None:
        super().__init__(
            name="real_estate_scraper",
            description="Scrapes real estate listings from online sources",
            llm_client=llm_client,
            memory_provider=memory_provider,
            tool_registry=tool_registry,
            skill_registry=skill_registry,
        )

    async def execute(self, task: AgentTask, context: AgentContext) -> AgentResult:
        criteria = task.input_data
        tool_input: dict[str, Any] = {}
        if criteria.get("city"):
            tool_input["city"] = criteria["city"]
        if criteria.get("max_price") is not None:
            tool_input["max_price"] = criteria["max_price"]
        if criteria.get("min_surface_m2") is not None:
            tool_input["min_surface_m2"] = criteria["min_surface_m2"]
        if criteria.get("min_rooms") is not None:
            tool_input["min_rooms"] = criteria["min_rooms"]
        if criteria.get("property_type"):
            tool_input["property_type"] = criteria["property_type"]
        if criteria.get("keywords"):
            tool_input["keywords"] = criteria["keywords"]

        if self.tool_registry is None:
            return AgentResult(
                task_id=task.task_id,
                agent_name=self.name,
                status="failed",
                output={},
                error="No tool registry available",
            )

        result = await self.tool_registry.run_tool(
            "search_real_estate_listings",
            tool_input,
        )

        if result.status == "failed":
            return AgentResult(
                task_id=task.task_id,
                agent_name=self.name,
                status="failed",
                output={},
                error=result.error,
            )

        raw_listings = result.output.get("results", [])
        listings = [self._to_listing(item) for item in raw_listings]

        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            status="success",
            output={"listings": [l.model_dump() for l in listings]},
        )

    def _to_listing(self, raw: dict[str, Any]) -> RealEstateListing:
        data = raw.get("data", {})
        return RealEstateListing(
            source=raw.get("source", ""),
            title=raw.get("title", ""),
            url=raw.get("url", ""),
            address=data.get("address"),
            city=data.get("city"),
            price=data.get("price"),
            surface_m2=data.get("surface_m2"),
            rooms=data.get("rooms"),
            contact_name=data.get("contact_name"),
            contact_phone=data.get("contact_phone"),
            contact_email=data.get("contact_email"),
            description=raw.get("content") or data.get("description"),
        )
