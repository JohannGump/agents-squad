from __future__ import annotations

import pytest

from squads.real_estate.schemas import RealEstateListing, RealEstateSearchCriteria
from squads.real_estate.sources import BaseRealEstateSource
from squads.real_estate.sources.registry import RealEstateSourceRegistry


class _FakeSource(BaseRealEstateSource):
    def __init__(
        self,
        name: str,
        listings: list[RealEstateListing] | None = None,
        fail: bool = False,
    ) -> None:
        super().__init__(name=name, description=f"{name} description")
        self._listings = listings or []
        self._fail = fail

    async def search(
        self,
        criteria: RealEstateSearchCriteria,
    ) -> list[RealEstateListing]:
        if self._fail:
            msg = f"{self.name} error"
            raise RuntimeError(msg)
        return self._listings


@pytest.fixture
def listing_a() -> RealEstateListing:
    return RealEstateListing(
        source="source_a",
        title="Listing A",
        url="https://a.example.com/1",
    )


@pytest.fixture
def listing_b() -> RealEstateListing:
    return RealEstateListing(
        source="source_b",
        title="Listing B",
        url="https://b.example.com/1",
    )


@pytest.fixture
def registry(
    listing_a: RealEstateListing,
    listing_b: RealEstateListing,
) -> RealEstateSourceRegistry:
    r = RealEstateSourceRegistry()
    r.register(_FakeSource("source_a", listings=[listing_a]))
    r.register(_FakeSource("source_b", listings=[listing_b]))
    return r


class TestRealEstateSourceRegistryRegister:
    def test_register_duplicate_raises(
        self,
        registry: RealEstateSourceRegistry,
    ) -> None:
        with pytest.raises(ValueError, match="already registered"):
            registry.register(_FakeSource("source_a"))

    def test_register_and_get(
        self,
        registry: RealEstateSourceRegistry,
    ) -> None:
        source = registry.get("source_a")
        assert source.name == "source_a"
        assert source.description == "source_a description"


class TestRealEstateSourceRegistryGet:
    def test_get_unknown_raises(
        self,
        registry: RealEstateSourceRegistry,
    ) -> None:
        with pytest.raises(KeyError, match="unknown"):
            registry.get("unknown")

    def test_exists(
        self,
        registry: RealEstateSourceRegistry,
    ) -> None:
        assert registry.exists("source_a") is True
        assert registry.exists("unknown") is False


class TestRealEstateSourceRegistryList:
    def test_list_sources(
        self,
        registry: RealEstateSourceRegistry,
    ) -> None:
        sources = registry.list_sources()
        names = {s["name"] for s in sources}
        assert names == {"source_a", "source_b"}


class TestRealEstateSourceRegistrySearchAll:
    @pytest.mark.asyncio
    async def test_search_all_returns_all_listings(
        self,
        registry: RealEstateSourceRegistry,
    ) -> None:
        criteria = RealEstateSearchCriteria(city="Paris")
        listings = await registry.search_all(criteria)

        assert len(listings) == 2
        assert listings[0].title == "Listing A"
        assert listings[1].title == "Listing B"

    @pytest.mark.asyncio
    async def test_search_all_continues_on_failure(
        self,
        listing_a: RealEstateListing,
        listing_b: RealEstateListing,
    ) -> None:
        r = RealEstateSourceRegistry()
        r.register(_FakeSource("failing", fail=True))
        r.register(_FakeSource("ok_a", listings=[listing_a]))
        r.register(_FakeSource("ok_b", listings=[listing_b]))

        criteria = RealEstateSearchCriteria(city="Lyon")
        listings = await r.search_all(criteria)

        assert len(listings) == 2

    @pytest.mark.asyncio
    async def test_search_all_all_fail_returns_empty(
        self,
    ) -> None:
        r = RealEstateSourceRegistry()
        r.register(_FakeSource("f1", fail=True))
        r.register(_FakeSource("f2", fail=True))

        criteria = RealEstateSearchCriteria(city="Nowhere")
        listings = await r.search_all(criteria)

        assert listings == []

    @pytest.mark.asyncio
    async def test_search_all_empty_registry(
        self,
    ) -> None:
        r = RealEstateSourceRegistry()
        criteria = RealEstateSearchCriteria(city="Paris")
        listings = await r.search_all(criteria)
        assert listings == []
