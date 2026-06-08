"""Test scraping Leboncoin — parsing __NEXT_DATA__ des résultats de recherche."""

from __future__ import annotations

import asyncio

from providers.real_estate.leboncoin_provider import LeboncoinProvider
from providers.scraping.httpx_scraper import HttpxScraperProvider
from squads.real_estate.schemas import RealEstateSearchCriteria


async def main() -> None:
    scraper = HttpxScraperProvider()
    leboncoin = LeboncoinProvider(scraper=scraper)

    criteria = RealEstateSearchCriteria(
        city="Lille",
        max_price=700000,
        property_type="apartment",
        keywords=["appartement"],
    )

    print(f"🔍 Recherche : {criteria.model_dump()}\n")
    url = leboncoin._build_search_url(criteria)
    print(f"   URL : {url}\n")

    listings = await leboncoin.search(criteria)

    print(f"✅ {len(listings)} annonce(s) trouvée(s)\n")
    print("=" * 60)

    for i, listing in enumerate(listings[:10], 1):
        print(f"\n--- #{i} ---")
        print(f"  Titre   : {listing.title}")
        print(f"  Prix    : {listing.price:,.0f} €" if listing.price else "  Prix    : N/C")
        print(f"  Surface : {listing.surface_m2} m²" if listing.surface_m2 else "  Surface : N/C")
        print(f"  Pièces  : {listing.rooms}" if listing.rooms else "  Pièces  : N/C")
        print(f"  Ville   : {listing.city}" if listing.city else "  Ville   : N/C")
        print(f"  URL     : {listing.url}")


if __name__ == "__main__":
    asyncio.run(main())
