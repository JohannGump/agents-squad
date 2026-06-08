"""Test après correction du bug params={}."""

from __future__ import annotations

import asyncio

from providers.scraping.httpx_scraper import HttpxScraperProvider


async def main() -> None:
    URL = "https://www.leboncoin.fr/recherche?category=10&locations=Lille&price=max-700000&text=appartement"
    scraper = HttpxScraperProvider()
    result = await scraper.fetch(URL)
    print(f"Provider fetch: size={len(result.html or '')}, has __NEXT_DATA__: {'__NEXT_DATA__' in (result.html or '')}")


if __name__ == "__main__":
    asyncio.run(main())
