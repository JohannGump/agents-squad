from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from core.agents.base import BaseAgent
from core.agents.schemas import AgentContext, AgentResult, AgentTask
from squads.real_estate.schemas import (
    ListingScore,
    RealEstateListing,
    RealEstateReport,
    RealEstateSearchCriteria,
)

if TYPE_CHECKING:
    from core.memory.base import MemoryProvider
    from core.models.base import BaseLLMClient
    from core.skills.registry import SkillRegistry
    from core.tools.registry import ToolRegistry


class RealEstateReportAgent(BaseAgent):
    def __init__(
        self,
        llm_client: BaseLLMClient,
        memory_provider: MemoryProvider,
        tool_registry: ToolRegistry | None = None,
        skill_registry: SkillRegistry | None = None,
    ) -> None:
        super().__init__(
            name="real_estate_reporter",
            description="Generates a structured real estate report",
            llm_client=llm_client,
            memory_provider=memory_provider,
            tool_registry=tool_registry,
            skill_registry=skill_registry,
        )

    async def execute(self, task: AgentTask, context: AgentContext) -> AgentResult:
        criteria_data = task.input_data.get("criteria", {})
        raw_listings = task.input_data.get("listings", [])
        raw_scores = task.input_data.get("scores", [])

        criteria = RealEstateSearchCriteria(**criteria_data)
        listings = [RealEstateListing(**item) for item in raw_listings]
        scores = [ListingScore(**item) for item in raw_scores]

        sorted_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i].score,
            reverse=True,
        )
        sorted_listings = [listings[i] for i in sorted_indices]
        sorted_scores = [scores[i] for i in sorted_indices]

        summary = self._build_summary(criteria, sorted_listings, sorted_scores)
        markdown = self._build_markdown(
            criteria, sorted_listings, sorted_scores, summary,
        )

        report = RealEstateReport(
            generated_at=datetime.now(),
            criteria=criteria,
            listings=sorted_listings,
            scores=sorted_scores,
            summary=summary,
            markdown_report=markdown,
        )

        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            status="success",
            output=report.model_dump(),
        )

    def _build_summary(
        self,
        criteria: RealEstateSearchCriteria,
        listings: list[RealEstateListing],
        scores: list[ListingScore],
    ) -> str:
        total = len(listings)
        recommended = sum(1 for s in scores if s.recommendation == "recommended")
        consider = sum(1 for s in scores if s.recommendation == "consider")

        parts = [f"Found {total} listing(s)"]
        if criteria.city:
            parts.append(f"in {criteria.city}")
        parts.append(".")
        if recommended:
            parts.append(f"{recommended} recommended, {consider} to consider.")
        else:
            parts.append("No listings strongly recommended.")

        prices = [l.price for l in listings if l.price is not None]
        if prices:
            avg_price = sum(prices) / len(prices)
            parts.append(f"Average price: {avg_price:,.0f}.")

        return " ".join(parts)

    def _build_markdown(
        self,
        criteria: RealEstateSearchCriteria,
        listings: list[RealEstateListing],
        scores: list[ListingScore],
        summary: str,
    ) -> str:
        lines: list[str] = ["# Real Estate Report", ""]
        if criteria.city:
            lines.append(f"**City:** {criteria.city}")
        if criteria.max_price is not None:
            lines.append(f"**Max price:** {criteria.max_price:,.0f}")
        if criteria.min_surface_m2 is not None:
            lines.append(f"**Min surface:** {criteria.min_surface_m2}m²")
        if criteria.property_type:
            lines.append(f"**Type:** {criteria.property_type}")
        lines.append("")

        lines.append("## Summary")
        lines.append(summary)
        lines.append("")

        lines.append("## Listings")
        lines.append("")

        for i, (listing, score) in enumerate(zip(listings, scores), 1):
            lines.append(f"### {i}. {listing.title}")
            lines.append("")
            lines.append(f"- **Source:** {listing.source}")
            lines.append(f"- **URL:** {listing.url}")
            if listing.address:
                lines.append(f"- **Address:** {listing.address}")
            if listing.city:
                lines.append(f"- **City:** {listing.city}")
            if listing.price is not None:
                lines.append(f"- **Price:** {listing.price:,.0f}")
            if listing.surface_m2 is not None:
                lines.append(f"- **Surface:** {listing.surface_m2}m²")
                if listing.price is not None and listing.surface_m2 > 0:
                    psm = listing.price / listing.surface_m2
                    lines.append(f"- **Price/m²:** {psm:,.0f}")
            if listing.rooms is not None:
                lines.append(f"- **Rooms:** {listing.rooms}")
            lines.append("")
            lines.append(f"- **Score:** {score.score}/10 — *{score.recommendation}*")
            if score.strengths:
                lines.append(f"- **Strengths:** {', '.join(score.strengths)}")
            if score.weaknesses:
                lines.append(f"- **Weaknesses:** {', '.join(score.weaknesses)}")
            if listing.contact_name:
                lines.append(f"- **Contact:** {listing.contact_name}")
            if listing.contact_email:
                lines.append(f"- **Email:** {listing.contact_email}")
            if listing.contact_phone:
                lines.append(f"- **Phone:** {listing.contact_phone}")
            if listing.description:
                desc = listing.description[:200]
                if len(listing.description) > 200:
                    desc += "..."
                lines.append(f"- **Description:** {desc}")
            lines.append("")

        return "\n".join(lines)
