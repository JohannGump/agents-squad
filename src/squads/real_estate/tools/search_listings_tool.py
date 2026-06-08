from __future__ import annotations

from typing import Any

from core.tools.base import BaseTool, ToolResult
from providers.scraping.base import BaseScraperProvider, ScrapingQuery


class SearchRealEstateListingsTool(BaseTool):
    def __init__(self, scraper_provider: BaseScraperProvider) -> None:
        super().__init__(
            name="search_real_estate_listings",
            description="Search real estate listings using a scraper provider",
        )
        self._scraper = scraper_provider

    async def run(self, input: dict[str, Any]) -> ToolResult:
        query = self._build_query(input)
        try:
            results = await self._scraper.search(query)
        except Exception as exc:
            return ToolResult(
                status="failed",
                output={},
                error=str(exc),
            )

        return ToolResult(
            status="success",
            output={
                "count": len(results),
                "results": [r.model_dump() for r in results],
            },
        )

    def _build_query(self, input: dict[str, Any]) -> ScrapingQuery:
        filters: dict[str, Any] = {}
        if input.get("max_price") is not None:
            filters["max_price"] = input["max_price"]
        if input.get("min_surface_m2") is not None:
            filters["min_surface_m2"] = input["min_surface_m2"]
        if input.get("min_rooms") is not None:
            filters["min_rooms"] = input["min_rooms"]
        if input.get("property_type") is not None:
            filters["property_type"] = input["property_type"]

        query_parts = ["real estate"]
        if input.get("city"):
            query_parts.append(f"in {input['city']}")
        if input.get("keywords"):
            query_parts.extend(input["keywords"])

        return ScrapingQuery(
            query=" ".join(query_parts),
            url=input.get("url"),
            filters=filters,
        )
