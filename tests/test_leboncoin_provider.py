from __future__ import annotations

import json
from typing import Any
from unittest.mock import AsyncMock

import pytest

from providers.real_estate.leboncoin_provider import LeboncoinProvider
from providers.scraping.base import BaseScraperProvider, ScrapingQuery, ScrapingResult
from squads.real_estate.schemas import RealEstateSearchCriteria


def _build_detail_html(
    subject: str = "Test Listing",
    price: list[int] | None = None,
    city: str | None = None,
    city_label: str | None = None,
    body: str | None = None,
    owner_name: str | None = None,
    attributes: list[dict] | None = None,
) -> str:
    ad: dict[str, Any] = {
        "subject": subject,
        "price": price or [150000],
    }
    if city or city_label:
        loc: dict[str, Any] = {}
        if city:
            loc["city"] = city
        if city_label:
            loc["city_label"] = city_label
        ad["location"] = loc
    if body:
        ad["body"] = body
    if owner_name:
        ad["owner"] = {"name": owner_name}
    if attributes:
        ad["attributes"] = attributes

    next_data = {
        "props": {
            "pageProps": {
                "ad": ad,
            },
        },
    }
    script = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(next_data)}</script>'
    return f"<html><head>{script}</head><body><p>content</p></body></html>"


def _build_search_html(
    ads: list[dict[str, Any]] | None = None,
) -> str:
    next_data = {
        "props": {
            "pageProps": {
                "searchData": {
                    "ads": ads or [],
                },
            },
        },
    }
    script = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(next_data)}</script>'
    return f"<html><head>{script}</head><body></body></html>"


class _MockScraper(BaseScraperProvider):
    def __init__(
        self,
        fetch_results: dict[str, ScrapingResult] | None = None,
    ) -> None:
        super().__init__(name="mock", description="mock")
        self.fetch_results = fetch_results or {}
        self.fetch_calls: list[str] = []

    async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
        return []

    async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
        self.fetch_calls.append(url)
        if url in self.fetch_results:
            return self.fetch_results[url]
        return ScrapingResult(source="mock", url=url)

    async def extract(
        self,
        content: str,
        schema: type[Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        return {}


class TestBuildUrl:
    def test_with_city_and_price(self) -> None:
        provider = LeboncoinProvider()
        criteria = RealEstateSearchCriteria(city="Paris", max_price=500000.0)
        url = provider._build_search_url(criteria)
        assert "leboncoin.fr/recherche?" in url
        assert "locations=Paris" in url
        assert "price=max-500000" in url

    def test_with_keywords(self) -> None:
        provider = LeboncoinProvider()
        criteria = RealEstateSearchCriteria(keywords=["appartement", "luxe"])
        url = provider._build_search_url(criteria)
        assert "text=appartement,luxe" in url

    def test_minimal(self) -> None:
        provider = LeboncoinProvider()
        criteria = RealEstateSearchCriteria()
        url = provider._build_search_url(criteria)
        assert "leboncoin.fr/recherche?" in url
        assert "category=10" in url


class TestExtractUrls:
    SEARCH_HTML = """
    <html><body>
      <a href="/annonces/paris/appartement-1">A1</a>
      <a href="/annonces/lysson/maison-2">A2</a>
      <a href="/annonces/marseille/studio-3">A3</a>
      <a href="/contact">Contact</a>
    </body></html>
    """

    def test_extracts_all(self) -> None:
        provider = LeboncoinProvider()
        urls = provider._extract_listing_urls(self.SEARCH_HTML)
        assert len(urls) == 3
        assert "leboncoin.fr/annonces/paris/appartement-1" in urls[0]

    def test_empty_html(self) -> None:
        provider = LeboncoinProvider()
        assert provider._extract_listing_urls("") == []

    def test_no_matches(self) -> None:
        provider = LeboncoinProvider()
        assert provider._extract_listing_urls("<html>Nothing</html>") == []


class TestParseDetail:
    def test_full_detail(self) -> None:
        provider = LeboncoinProvider()
        html = _build_detail_html(
            subject="Bel appartement Paris 9e",
            price=[350000],
            city="Paris",
            city_label="Paris 75009",
            body="Appartement lumineux proche commerces",
            owner_name="Jean Dupont",
            attributes=[
                {"key": "square", "value": "65", "unit": "m²"},
                {"key": "rooms", "value": "3"},
            ],
        )
        listing = provider._parse_detail_page(
            "https://www.leboncoin.fr/ad/test",
            html,
        )
        assert listing is not None
        assert listing.source == "leboncoin"
        assert listing.title == "Bel appartement Paris 9e"
        assert listing.price == 350000.0
        assert listing.surface_m2 == 65.0
        assert listing.rooms == 3
        assert listing.city == "Paris"
        assert listing.address == "Paris 75009"
        assert listing.contact_name == "Jean Dupont"
        assert listing.description == "Appartement lumineux proche commerces"

    def test_minimal(self) -> None:
        provider = LeboncoinProvider()
        html = _build_detail_html(subject="Petit studio", price=[500])
        listing = provider._parse_detail_page("https://leboncoin.fr/ad/minimal", html)
        assert listing is not None
        assert listing.title == "Petit studio"
        assert listing.price == 500.0
        assert listing.surface_m2 is None
        assert listing.rooms is None
        assert listing.address is None

    def test_missing_title_returns_none(self) -> None:
        provider = LeboncoinProvider()
        html = "<html><body><p>no title</p></body></html>"
        listing = provider._parse_detail_page("https://leboncoin.fr/ad/bad", html)
        assert listing is None

    def test_empty_html_returns_none(self) -> None:
        provider = LeboncoinProvider()
        listing = provider._parse_detail_page("https://leboncoin.fr/ad/empty", "")
        assert listing is None


class TestParseSearchResults:
    @pytest.mark.asyncio
    async def test_parse_search_ads(self) -> None:
        provider = LeboncoinProvider()
        html = _build_search_html(ads=[
            {
                "list_id": 1,
                "subject": "T2 St Cyr",
                "price": [730],
                "url": "https://www.leboncoin.fr/ad/locations/1",
                "location": {"city": "Saint-Cyr-sur-Loire", "zipcode": "37540"},
                "attributes": [
                    {"key": "square", "value": "47", "unit": "m²"},
                    {"key": "rooms", "value": "2"},
                ],
            },
            {
                "list_id": 2,
                "subject": "T4 duplex",
                "price": [1750],
                "url": "https://www.leboncoin.fr/ad/locations/2",
                "location": {"city": "Bordeaux", "zipcode": "33000"},
                "attributes": [
                    {"key": "square", "value": "95"},
                    {"key": "rooms", "value": "5"},
                ],
            },
        ])
        criteria = RealEstateSearchCriteria(city="Paris")
        listings = await provider._parse_listings_from_search(html, criteria)

        assert len(listings) == 2
        assert listings[0].title == "T2 St Cyr"
        assert listings[0].price == 730.0
        assert listings[0].surface_m2 == 47.0
        assert listings[0].rooms == 2
        assert listings[0].city == "Saint-Cyr-sur-Loire"
        assert listings[1].title == "T4 duplex"
        assert listings[1].price == 1750.0
        assert listings[1].surface_m2 == 95.0
        assert listings[1].rooms == 5
        assert listings[1].city == "Bordeaux"

    @pytest.mark.asyncio
    async def test_empty_ads(self) -> None:
        provider = LeboncoinProvider()
        html = _build_search_html(ads=[])
        listings = await provider._parse_listings_from_search(html, RealEstateSearchCriteria())
        assert listings == []

    @pytest.mark.asyncio
    async def test_no_next_data_falls_back_to_urls(self) -> None:
        provider = LeboncoinProvider()
        provider._scraper = _MockScraper(fetch_results={
            "https://www.leboncoin.fr/annonces/test": ScrapingResult(
                source="mock", url="https://leboncoin.fr/annonces/test",
                html=_build_detail_html(subject="Fallback", price=[300]),
            ),
        })
        html = '<html><a href="/annonces/test">Test</a></html>'
        listings = await provider._parse_listings_from_search(html, RealEstateSearchCriteria())
        assert len(listings) == 1
        assert listings[0].title == "Fallback"

    @pytest.mark.asyncio
    async def test_fallback_detail_can_return_none(self) -> None:
        provider = LeboncoinProvider()
        provider._scraper = _MockScraper(fetch_results={
            "https://www.leboncoin.fr/annonces/test": ScrapingResult(
                source="mock", url="https://leboncoin.fr/annonces/test",
                html="<html></html>",
            ),
        })
        html = '<html><a href="/annonces/test">Test</a></html>'
        listings = await provider._parse_listings_from_search(html, RealEstateSearchCriteria())
        assert listings == []


class TestSearch:
    @pytest.mark.asyncio
    async def test_full_flow(self) -> None:
        scraper = _MockScraper(fetch_results={
            "https://www.leboncoin.fr/recherche?category=10&locations=Paris&price=max-300000&rooms=max-2":
                ScrapingResult(
                    source="mock",
                    url="search-url",
                    html=_build_search_html(ads=[
                        {
                            "list_id": 1,
                            "subject": "Appartement Paris 1",
                            "price": [150000],
                            "url": "https://www.leboncoin.fr/ad/locations/1",
                            "location": {"city": "Paris"},
                            "attributes": [
                                {"key": "square", "value": "50"},
                                {"key": "rooms", "value": "3"},
                            ],
                        },
                        {
                            "list_id": 2,
                            "subject": "Maison Lyon 2",
                            "price": [250000],
                            "url": "https://www.leboncoin.fr/ad/locations/2",
                            "location": {"city": "Lyon"},
                            "attributes": [
                                {"key": "square", "value": "100"},
                                {"key": "rooms", "value": "5"},
                            ],
                        },
                    ]),
                ),
        })
        provider = LeboncoinProvider(scraper=scraper)
        criteria = RealEstateSearchCriteria(
            city="Paris", max_price=300000.0, min_rooms=2,
        )
        listings = await provider.search(criteria)

        assert len(listings) == 2
        assert listings[0].source == "leboncoin"
        assert listings[0].city == "Paris"
        assert listings[1].city == "Lyon"

    @pytest.mark.asyncio
    async def test_empty_results(self) -> None:
        scraper = _MockScraper()
        provider = LeboncoinProvider(scraper=scraper)
        criteria = RealEstateSearchCriteria(city="Nowhere")
        listings = await provider.search(criteria)
        assert listings == []

    @pytest.mark.asyncio
    async def test_no_network_calls_in_tests(self) -> None:
        scraper = AsyncMock(spec=BaseScraperProvider)
        scraper.fetch = AsyncMock(return_value=ScrapingResult(source="mock", url="x"))
        provider = LeboncoinProvider(scraper=scraper)
        criteria = RealEstateSearchCriteria(city="Paris")
        listings = await provider.search(criteria)
        assert listings == []
        scraper.fetch.assert_awaited_once()


class TestMapping:
    def test_default(self) -> None:
        assert LeboncoinProvider._map_property_type(None) == "10"
        assert LeboncoinProvider._map_property_type("unknown") == "10"

    def test_house(self) -> None:
        assert LeboncoinProvider._map_property_type("house") == "9"

    def test_apartment(self) -> None:
        assert LeboncoinProvider._map_property_type("apartment") == "10"
