from __future__ import annotations

from typing import Any

from providers.scraping.base import BaseScraperProvider, ScrapingQuery, ScrapingResult


class CompositeScraperProvider(BaseScraperProvider):
    def __init__(
        self,
        providers: list[BaseScraperProvider],
        stop_on_first_success: bool = True,
    ) -> None:
        super().__init__(
            name="composite_scraper",
            description="Scraper that chains multiple providers with fallback",
        )
        self._providers = providers
        self._stop_on_first_success = stop_on_first_success

    async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
        errors: dict[str, str] = {}
        all_results: list[ScrapingResult] = []

        for provider in self._providers:
            try:
                results = await provider.search(query)
                if self._stop_on_first_success and results:
                    return results
                all_results.extend(results)
            except Exception as exc:
                errors[provider.name] = str(exc)

        if not all_results and errors:
            details = "; ".join(f"{k}: {v}" for k, v in errors.items())
            raise RuntimeError(
                f"All {len(self._providers)} scraper(s) failed: {details}"
            )

        return all_results

    async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
        errors: dict[str, str] = {}

        for provider in self._providers:
            try:
                return await provider.fetch(url, **kwargs)
            except Exception as exc:
                errors[provider.name] = str(exc)

        details = "; ".join(f"{k}: {v}" for k, v in errors.items())
        raise RuntimeError(
            f"All {len(self._providers)} scraper(s) failed to fetch {url}: {details}"
        )

    async def extract(
        self,
        content: str,
        schema: type[Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        errors: dict[str, str] = {}

        for provider in self._providers:
            try:
                return await provider.extract(content, schema=schema, **kwargs)
            except Exception as exc:
                errors[provider.name] = str(exc)

        details = "; ".join(f"{k}: {v}" for k, v in errors.items())
        raise RuntimeError(
            f"All {len(self._providers)} scraper(s) failed to extract: {details}"
        )
