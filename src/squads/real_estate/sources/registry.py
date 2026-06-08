from __future__ import annotations

from squads.real_estate.schemas import RealEstateListing, RealEstateSearchCriteria
from squads.real_estate.sources import BaseRealEstateSource


class RealEstateSourceRegistry:
    def __init__(self) -> None:
        self._sources: dict[str, BaseRealEstateSource] = {}

    def register(self, source: BaseRealEstateSource) -> None:
        if source.name in self._sources:
            raise ValueError(
                f"Real estate source '{source.name}' is already registered"
            )
        self._sources[source.name] = source

    def get(self, name: str) -> BaseRealEstateSource:
        if name not in self._sources:
            raise KeyError(f"Real estate source '{name}' not found")
        return self._sources[name]

    def exists(self, name: str) -> bool:
        return name in self._sources

    def list_sources(self) -> list[dict[str, str]]:
        return [
            {"name": source.name, "description": source.description}
            for source in self._sources.values()
        ]

    async def search_all(
        self,
        criteria: RealEstateSearchCriteria,
    ) -> list[RealEstateListing]:
        all_listings: list[RealEstateListing] = []
        errors: dict[str, str] = {}

        for source in self._sources.values():
            try:
                results = await source.search(criteria)
                for listing in results:
                    listing.raw_data["source_error"] = None
                all_listings.extend(results)
            except Exception as exc:
                errors[source.name] = str(exc)

        for listing in all_listings:
            if listing.source in errors:
                listing.raw_data["source_error"] = errors[listing.source]

        return all_listings
