from __future__ import annotations

import asyncio
from typing import Any

from pydantic import BaseModel

from core.agents.schemas import AgentTask
from core.memory.base import MemoryProvider
from core.models.base import BaseLLMClient, GenerationConfig, ModelConfig
from core.skills.registry import SkillRegistry
from core.tools.registry import ToolRegistry
from providers.memory.in_memory import InMemoryMemoryProvider
from providers.scraping.base import BaseScraperProvider, ScrapingQuery, ScrapingResult
from squads.real_estate.squad import RealEstateSquad


class FakeLLMClient(BaseLLMClient):
    def __init__(self) -> None:
        super().__init__(
            name="fake_llm",
            config=ModelConfig(model="fake"),
        )

    async def generate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> str:
        return f"[Fake LLM] would generate response for: {prompt[:60]}..."

    async def generate_json(
        self,
        prompt: str,
        schema: type[BaseModel],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> BaseModel:
        return schema()


class FakeScraperProvider(BaseScraperProvider):
    def __init__(self) -> None:
        super().__init__(
            name="fake_scraper",
            description="Fake scraper returning mock listings",
        )

    async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
        return [
            ScrapingResult(
                source="demo",
                url="https://example.com/listing-1",
                title="Bel appartement 3 pièces centre-ville",
                content="Appartement lumineux avec balcon, cuisine équipée, proche commerces.",
                data={
                    "address": "12 Rue de la Libération, Luxembourg",
                    "city": "Luxembourg",
                    "price": 495000.0,
                    "surface_m2": 75.0,
                    "rooms": 3,
                    "contact_name": "Marie Dupont",
                    "contact_email": "marie@example.com",
                    "contact_phone": "+352 123 456",
                },
            ),
            ScrapingResult(
                source="demo",
                url="https://example.com/listing-2",
                title="Appartement 2 chambres quartier Kirchberg",
                content="Appartement moderne avec parking et terrasse, vue dégagée.",
                data={
                    "address": "5 Avenue John F. Kennedy, Luxembourg",
                    "city": "Luxembourg",
                    "price": 650000.0,
                    "surface_m2": 85.0,
                    "rooms": 2,
                    "contact_name": "Jean Weber",
                    "contact_email": "jean@example.com",
                },
            ),
            ScrapingResult(
                source="demo",
                url="https://example.com/listing-3",
                title="Studio à rénover secteur gare",
                content="Studio nécessitant des travaux de rénovation, bon potentiel.",
                data={
                    "address": "3 Rue de Strasbourg, Luxembourg",
                    "city": "Luxembourg",
                    "price": 290000.0,
                    "surface_m2": 35.0,
                    "rooms": 1,
                    "contact_phone": "+352 789 012",
                },
            ),
            ScrapingResult(
                source="demo",
                url="https://example.com/listing-4",
                title="Grand duplex 5 pièces Limpertsberg",
                content="Duplex spacieux avec jardin, calme et bien situé.",
                data={
                    "address": "8 Rue de l'Abbé Lemire, Luxembourg",
                    "city": "Luxembourg",
                    "price": 720000.0,
                    "surface_m2": 120.0,
                    "rooms": 5,
                    "contact_name": "Claude Schmit",
                    "contact_email": "claude@example.com",
                    "contact_phone": "+352 456 789",
                },
            ),
        ]

    async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
        return ScrapingResult(source="demo", url=url, title="Fetched page")

    async def extract(
        self,
        content: str,
        schema: type[BaseModel] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        return {}


async def main() -> None:
    llm_client = FakeLLMClient()
    memory_provider: MemoryProvider = InMemoryMemoryProvider()
    scraper_provider = FakeScraperProvider()
    tool_registry = ToolRegistry()
    skill_registry = SkillRegistry()

    squad = RealEstateSquad(
        llm_client=llm_client,
        memory_provider=memory_provider,
        scraper_provider=scraper_provider,
        tool_registry=tool_registry,
        skill_registry=skill_registry,
    )

    task = AgentTask(
        task_id="demo-001",
        objective="Trouver les meilleures annonces d'appartements à Luxembourg-ville sous 700000 euros",
        input_data={
            "city": "Luxembourg",
            "max_price": 700000,
            "min_surface_m2": 40,
            "min_rooms": 2,
            "property_type": "apartment",
            "keywords": ["appartement", "luxembourg"],
        },
    )

    result = await squad.run(task)

    if result.status == "failed":
        print(f"[ERROR] {result.error}")
        return

    report = result.output
    print(report.get("markdown_report", "No report generated"))


if __name__ == "__main__":
    asyncio.run(main())
