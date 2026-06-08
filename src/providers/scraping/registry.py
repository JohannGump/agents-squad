from __future__ import annotations

from providers.scraping.base import BaseScraperProvider


class ScraperProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, BaseScraperProvider] = {}

    def register(self, provider: BaseScraperProvider) -> None:
        if provider.name in self._providers:
            raise ValueError(
                f"Scraper provider '{provider.name}' is already registered"
            )
        self._providers[provider.name] = provider

    def get(self, name: str) -> BaseScraperProvider:
        if name not in self._providers:
            raise KeyError(f"Scraper provider '{name}' not found")
        return self._providers[name]

    def exists(self, name: str) -> bool:
        return name in self._providers

    def list_providers(self) -> list[dict[str, str]]:
        return [
            {"name": provider.name, "description": provider.description}
            for provider in self._providers.values()
        ]
