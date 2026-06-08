from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock

import pytest
from pydantic import BaseModel

from core.agents.schemas import AgentContext, AgentResult, AgentTask
from core.memory.base import MemoryProvider
from core.models.base import BaseLLMClient, GenerationConfig, ModelConfig
from providers.memory.in_memory import InMemoryMemoryProvider
from providers.scraping.base import BaseScraperProvider, ScrapingQuery, ScrapingResult
from squads.real_estate.squad import RealEstateSquad


class _FakeLLM(BaseLLMClient):
    def __init__(self) -> None:
        super().__init__(name="test_llm", config=ModelConfig(model="test"))

    async def generate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> str:
        return "mock response"

    async def generate_json(
        self,
        prompt: str,
        schema: type[BaseModel],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> BaseModel:
        return schema()


class _FakeScraper(BaseScraperProvider):
    def __init__(self) -> None:
        super().__init__(name="test_scraper", description="test")

    async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
        return [
            ScrapingResult(
                source="test",
                url="https://test.com/1",
                title="Test Listing 1",
                content="Great apartment",
                data={
                    "address": "1 Main St",
                    "city": "TestCity",
                    "price": 300000.0,
                    "surface_m2": 60.0,
                    "rooms": 2,
                    "contact_name": "Test Agent",
                    "contact_email": "agent@test.com",
                },
            ),
            ScrapingResult(
                source="test",
                url="https://test.com/2",
                title="Test Listing 2",
                content="Needs renovation",
                data={
                    "address": "2 Main St",
                    "city": "TestCity",
                    "price": 150000.0,
                    "surface_m2": 40.0,
                    "rooms": 1,
                },
            ),
        ]

    async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
        return ScrapingResult(source="test", url=url, title="fetched")

    async def extract(
        self,
        content: str,
        schema: type[Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        return {}


@pytest.fixture
def squad() -> RealEstateSquad:
    return RealEstateSquad(
        llm_client=_FakeLLM(),
        memory_provider=InMemoryMemoryProvider(),
        scraper_provider=_FakeScraper(),
    )


@pytest.fixture
def sample_task() -> AgentTask:
    return AgentTask(
        task_id="test-001",
        objective="Find listings in TestCity",
        input_data={
            "city": "TestCity",
            "max_price": 500000,
            "min_surface_m2": 30,
            "min_rooms": 1,
        },
    )


class TestFullSuccess:
    @pytest.mark.asyncio
    async def test_returns_report(self, squad: RealEstateSquad, sample_task: AgentTask) -> None:
        result = await squad.run(sample_task)

        assert result.status == "success"
        assert result.agent_name == "real_estate_squad"
        assert "listings" in result.output
        assert "scores" in result.output
        assert result.output.get("markdown_report")

    @pytest.mark.asyncio
    async def test_contains_listings_and_scores(self, squad: RealEstateSquad, sample_task: AgentTask) -> None:
        result = await squad.run(sample_task)

        assert len(result.output.get("listings", [])) == 2
        assert len(result.output.get("scores", [])) == 2

    @pytest.mark.asyncio
    async def test_report_has_markdown(self, squad: RealEstateSquad, sample_task: AgentTask) -> None:
        result = await squad.run(sample_task)
        assert "## Summary" in result.output["markdown_report"]


class TestScraperFailure:
    @pytest.fixture
    def failing_squad(self) -> RealEstateSquad:
        class _FailingScraper(BaseScraperProvider):
            def __init__(self) -> None:
                super().__init__(name="fail", description="fail")

            async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
                msg = "search unavailable"
                raise RuntimeError(msg)

            async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
                raise RuntimeError("fail")

            async def extract(self, content: str, schema: type[Any] | None = None, **kwargs: Any) -> dict[str, Any]:
                return {}

        return RealEstateSquad(
            llm_client=_FakeLLM(),
            memory_provider=InMemoryMemoryProvider(),
            scraper_provider=_FailingScraper(),
        )

    @pytest.mark.asyncio
    async def test_returns_failed(self, failing_squad: RealEstateSquad, sample_task: AgentTask) -> None:
        result = await failing_squad.run(sample_task)

        assert result.status == "failed"
        assert "search unavailable" in (result.error or "")

    @pytest.mark.asyncio
    async def test_analyzer_not_called(self, failing_squad: RealEstateSquad, sample_task: AgentTask) -> None:
        spy = AsyncMock(wraps=failing_squad._analyzer)
        failing_squad._analyzer = spy  # type: ignore[assignment]

        await failing_squad.run(sample_task)

        spy.run.assert_not_awaited()


class TestAnalyzerFailure:
    @pytest.fixture
    def failing_squad(self) -> RealEstateSquad:
        class _FakeScraperOk(BaseScraperProvider):
            def __init__(self) -> None:
                super().__init__(name="ok", description="ok")
            async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
                return [ScrapingResult(source="test", url="https://x.com/1", title="Ok")]
            async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
                return ScrapingResult(source="test", url=url, title="ok")
            async def extract(self, content: str, schema: type[Any] | None = None, **kwargs: Any) -> dict[str, Any]:
                return {}

        class _BrokenAnalyzerAgent:
            name = "broken_analyzer"
            description = ""
            async def run(self, task: AgentTask, context: AgentContext) -> AgentResult:
                return AgentResult(
                    task_id=task.task_id,
                    agent_name="broken_analyzer",
                    status="failed",
                    output={},
                    error="scoring engine crashed",
                )

        squad = RealEstateSquad(
            llm_client=_FakeLLM(),
            memory_provider=InMemoryMemoryProvider(),
            scraper_provider=_FakeScraperOk(),
        )
        squad._analyzer = _BrokenAnalyzerAgent()  # type: ignore[assignment]
        squad._graph = squad._build_graph()
        return squad

    @pytest.mark.asyncio
    async def test_returns_failed(self, failing_squad: RealEstateSquad, sample_task: AgentTask) -> None:
        result = await failing_squad.run(sample_task)
        assert result.status == "failed"
        assert "scoring engine crashed" in (result.error or "")

    @pytest.mark.asyncio
    async def test_reporter_not_called(self, failing_squad: RealEstateSquad, sample_task: AgentTask) -> None:
        spy = AsyncMock(wraps=failing_squad._reporter)
        failing_squad._reporter = spy  # type: ignore[assignment]
        failing_squad._graph = failing_squad._build_graph()

        await failing_squad.run(sample_task)

        spy.run.assert_not_awaited()


class TestReporterFailure:
    @pytest.fixture
    def failing_squad(self) -> RealEstateSquad:
        class _FakeScraperOk(BaseScraperProvider):
            def __init__(self) -> None:
                super().__init__(name="ok", description="ok")
            async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
                return [ScrapingResult(source="test", url="https://x.com/1", title="Ok", data={"price": 100.0})]
            async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
                return ScrapingResult(source="test", url=url, title="ok")
            async def extract(self, content: str, schema: type[Any] | None = None, **kwargs: Any) -> dict[str, Any]:
                return {}

        class _BrokenReporterAgent:
            name = "broken_reporter"
            description = ""
            async def run(self, task: AgentTask, context: AgentContext) -> AgentResult:
                return AgentResult(
                    task_id=task.task_id,
                    agent_name="broken_reporter",
                    status="failed",
                    output={},
                    error="report generation timeout",
                )

        squad = RealEstateSquad(
            llm_client=_FakeLLM(),
            memory_provider=InMemoryMemoryProvider(),
            scraper_provider=_FakeScraperOk(),
        )
        squad._reporter = _BrokenReporterAgent()  # type: ignore[assignment]
        squad._graph = squad._build_graph()
        return squad

    @pytest.mark.asyncio
    async def test_returns_failed(self, failing_squad: RealEstateSquad, sample_task: AgentTask) -> None:
        result = await failing_squad.run(sample_task)
        assert result.status == "failed"
        assert "report generation timeout" in (result.error or "")
