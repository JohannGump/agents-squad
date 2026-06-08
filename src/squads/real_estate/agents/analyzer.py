from __future__ import annotations

from typing import TYPE_CHECKING

from core.agents.base import BaseAgent
from core.agents.schemas import AgentContext, AgentResult, AgentTask
from squads.real_estate.schemas import ListingScore, RealEstateListing

if TYPE_CHECKING:
    from core.memory.base import MemoryProvider
    from core.models.base import BaseLLMClient
    from core.skills.registry import SkillRegistry
    from core.tools.registry import ToolRegistry

NEGATIVE_KEYWORDS: list[str] = [
    "urgent", "viager", "travaux", "à rénover", "ruine",
    "humide", "insalubre", "sans vis-à-vis",
]


class RealEstateAnalyzerAgent(BaseAgent):
    def __init__(
        self,
        llm_client: BaseLLMClient,
        memory_provider: MemoryProvider,
        tool_registry: ToolRegistry | None = None,
        skill_registry: SkillRegistry | None = None,
    ) -> None:
        super().__init__(
            name="real_estate_analyzer",
            description="Analyzes and scores real estate listings",
            llm_client=llm_client,
            memory_provider=memory_provider,
            tool_registry=tool_registry,
            skill_registry=skill_registry,
        )

    async def execute(self, task: AgentTask, context: AgentContext) -> AgentResult:
        raw_listings = task.input_data.get("listings", [])
        listings = [RealEstateListing(**item) for item in raw_listings]

        scores = [self._score_listing(l) for l in listings]

        return AgentResult(
            task_id=task.task_id,
            agent_name=self.name,
            status="success",
            output={"scores": [s.model_dump() for s in scores]},
        )

    def _score_listing(self, listing: RealEstateListing) -> ListingScore:
        score = 0.0
        strengths: list[str] = []
        weaknesses: list[str] = []

        if listing.price is not None:
            score += 2.0
            strengths.append("price available")
        else:
            weaknesses.append("no price")

        if listing.surface_m2 is not None:
            score += 2.0
            strengths.append("surface area available")
            if listing.price is not None and listing.surface_m2 > 0:
                price_per_m2 = listing.price / listing.surface_m2
                if price_per_m2 < 5000:
                    score += 1.5
                    strengths.append(f"good price/m² ({price_per_m2:.0f})")
                elif price_per_m2 > 15000:
                    score -= 1.0
                    weaknesses.append(f"high price/m² ({price_per_m2:.0f})")
        else:
            weaknesses.append("no surface area")

        if listing.rooms is not None:
            score += 1.0
            strengths.append(f"{listing.rooms} rooms")

        if listing.address or listing.city:
            score += 1.0
            strengths.append("location available")
        else:
            weaknesses.append("no location")

        if listing.contact_name or listing.contact_email or listing.contact_phone:
            score += 1.0
            strengths.append("contact available")
        else:
            weaknesses.append("no contact")

        if listing.description:
            desc_lower = listing.description.lower()
            found_negatives = [kw for kw in NEGATIVE_KEYWORDS if kw in desc_lower]
            if found_negatives:
                penalty = len(found_negatives) * 1.5
                score -= penalty
                weaknesses.append(f"negative keywords: {', '.join(found_negatives)}")
        else:
            weaknesses.append("no description")

        score = max(0.0, min(score, 10.0))

        if score >= 7.0:
            recommendation = "recommended"
        elif score >= 4.0:
            recommendation = "consider"
        else:
            recommendation = "skip"

        return ListingScore(
            listing_url=listing.url,
            score=round(score, 1),
            strengths=strengths,
            weaknesses=weaknesses,
            recommendation=recommendation,
        )
