from __future__ import annotations

from typing import Any

import pytest

from providers.scraping.base import BaseScraperProvider, ScrapingQuery, ScrapingResult
from providers.scraping.composite_scraper import CompositeScraperProvider


class _OkProvider(BaseScraperProvider):
    def __init__(self, name: str = "ok") -> None:
        super().__init__(name=name, description="always succeeds")

    async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
        return [
            ScrapingResult(source=self.name, url="https://ok.example.com", title="OK"),
        ]

    async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
        return ScrapingResult(
            source=self.name, url=url, title="OK", content="ok content",
        )

    async def extract(
        self,
        content: str,
        schema: type[Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        return {"from": self.name, "text": content[:20]}


class _FailProvider(BaseScraperProvider):
    def __init__(self, name: str = "fail") -> None:
        super().__init__(name=name, description="always fails")

    async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
        msg = f"{self.name} search error"
        raise RuntimeError(msg)

    async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
        msg = f"{self.name} fetch error"
        raise RuntimeError(msg)

    async def extract(
        self,
        content: str,
        schema: type[Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        msg = f"{self.name} extract error"
        raise RuntimeError(msg)


class _SlowProvider(BaseScraperProvider):
    """Provider that returns results only on second call pattern."""

    def __init__(self, name: str = "slow") -> None:
        super().__init__(name=name, description="returns empty search")
        self._called = False

    async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
        return []

    async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
        return ScrapingResult(source=self.name, url=url, title="slow")

    async def extract(
        self,
        content: str,
        schema: type[Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        return {"from": self.name}


@pytest.fixture
def fail_then_ok() -> CompositeScraperProvider:
    return CompositeScraperProvider(
        providers=[_FailProvider("fail1"), _OkProvider("ok1")],
    )


@pytest.fixture
def all_fail() -> CompositeScraperProvider:
    return CompositeScraperProvider(
        providers=[_FailProvider("f1"), _FailProvider("f2")],
    )


@pytest.fixture
def stop_on_first_false() -> CompositeScraperProvider:
    return CompositeScraperProvider(
        providers=[_FailProvider("fail1"), _OkProvider("ok1")],
        stop_on_first_success=False,
    )


# ---- search ----


@pytest.mark.asyncio
async def test_search_falls_back_on_failure(
    fail_then_ok: CompositeScraperProvider,
) -> None:
    results = await fail_then_ok.search(ScrapingQuery(query="test"))
    assert len(results) == 1
    assert results[0].source == "ok1"


@pytest.mark.asyncio
async def test_search_all_fail_raises(all_fail: CompositeScraperProvider) -> None:
    with pytest.raises(RuntimeError) as exc_info:
        await all_fail.search(ScrapingQuery(query="test"))
    assert "All 2 scraper(s) failed" in str(exc_info.value)


@pytest.mark.asyncio
async def test_search_collects_all_when_stop_false(
    stop_on_first_false: CompositeScraperProvider,
) -> None:
    results = await stop_on_first_false.search(ScrapingQuery(query="test"))
    assert len(results) == 1
    assert results[0].source == "ok1"


# ---- fetch ----


@pytest.mark.asyncio
async def test_fetch_falls_back_on_failure(
    fail_then_ok: CompositeScraperProvider,
) -> None:
    result = await fail_then_ok.fetch("https://example.com")
    assert result.source == "ok1"
    assert result.title == "OK"


@pytest.mark.asyncio
async def test_fetch_all_fail_raises(all_fail: CompositeScraperProvider) -> None:
    with pytest.raises(RuntimeError) as exc_info:
        await all_fail.fetch("https://example.com")
    assert "All 2 scraper(s) failed to fetch" in str(exc_info.value)


# ---- extract ----


@pytest.mark.asyncio
async def test_extract_falls_back_on_failure(
    fail_then_ok: CompositeScraperProvider,
) -> None:
    result = await fail_then_ok.extract("<html></html>")
    assert result["from"] == "ok1"


@pytest.mark.asyncio
async def test_extract_all_fail_raises(all_fail: CompositeScraperProvider) -> None:
    with pytest.raises(RuntimeError) as exc_info:
        await all_fail.extract("<html></html>")
    assert "All 2 scraper(s) failed to extract" in str(exc_info.value)


# ---- stop_on_first_success = False with empty results ----


@pytest.mark.asyncio
async def test_search_skip_empty_providers() -> None:
    composite = CompositeScraperProvider(
        providers=[_SlowProvider("slow1"), _OkProvider("ok2")],
        stop_on_first_success=False,
    )
    results = await composite.search(ScrapingQuery(query="test"))
    assert len(results) == 1
    assert results[0].source == "ok2"
