"""Test détail d'une annonce Leboncoin via __NEXT_DATA__."""

from __future__ import annotations

import asyncio

from providers.real_estate.leboncoin_provider import LeboncoinProvider
from providers.scraping.httpx_scraper import HttpxScraperProvider


async def main() -> None:
    scraper = HttpxScraperProvider()
    leboncoin = LeboncoinProvider(scraper=scraper)

    url = "https://www.leboncoin.fr/ad/locations/3198828566"
    detail = await leboncoin.fetch_detail(url)

    if detail:
        print(f"Titre       : {detail.title}")
        print(f"Prix        : {detail.price}")
        print(f"Surface     : {detail.surface_m2} m²")
        print(f"Pièces      : {detail.rooms}")
        print(f"Ville       : {detail.city}")
        print(f"Adresse     : {detail.address}")
        print(f"Contact     : {detail.contact_name}")
        print(f"Description : {(detail.description or '')[:300]}")
    else:
        print("Échec du parsing détail")


if __name__ == "__main__":
    asyncio.run(main())
