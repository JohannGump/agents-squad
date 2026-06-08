"""Analyse les annonces embarquées dans la page de recherche."""

from __future__ import annotations

import asyncio
import json

from bs4 import BeautifulSoup
from httpx import AsyncClient

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9",
}

SEARCH_URL = "https://www.leboncoin.fr/recherche?category=10&city=luxembourg&text=appartement"


async def main() -> None:
    async with AsyncClient(timeout=30, headers=HEADERS, follow_redirects=True) as c:
        resp = await c.get(SEARCH_URL)
        resp.raise_for_status()
        html = resp.text

    soup = BeautifulSoup(html, "html.parser")
    script = soup.find("script", id="__NEXT_DATA__", type="application/json")
    data = json.loads(script.string)
    ads = data["props"]["pageProps"]["searchData"]["ads"]

    print(f"Annonces trouvées: {len(ads)}\n")

    for i, ad in enumerate(ads[:5], 1):
        print(f"--- Annonce #{i} ---")
        print(f"  list_id     : {ad.get('list_id')}")
        print(f"  subject     : {ad.get('subject')}")
        print(f"  price       : {ad.get('price')}")
        print(f"  url         : {ad.get('url')}")
        print(f"  category_id : {ad.get('category_id')}")
        print(f"  images      : {len(ad.get('images', []))}")
        location = ad.get("location", {})
        if location:
            print(f"  location    : city={location.get('city')}, zipcode={location.get('zipcode')}")
        attributes = ad.get("attributes", [])
        for attr in attributes:
            if isinstance(attr, dict) and attr.get("key") in ("square", "rooms"):
                print(f"  {attr['key']:12s}: {attr.get('value')} {attr.get('unit', '')}")
        print()


if __name__ == "__main__":
    asyncio.run(main())
