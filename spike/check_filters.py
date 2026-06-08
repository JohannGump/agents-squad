"""Vérifie si les filtres sont appliqués côté serveur."""

from __future__ import annotations

import asyncio
import json

from bs4 import BeautifulSoup
from httpx import AsyncClient

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}


async def main() -> None:
    url = "https://www.leboncoin.fr/recherche?category=10&locations=Lille&price=max-700000&text=appartement"
    async with AsyncClient(timeout=30, headers=HEADERS, follow_redirects=True) as c:
        resp = await c.get(url)

    soup = BeautifulSoup(resp.text, "html.parser")
    script = soup.find("script", id="__NEXT_DATA__", type="application/json")
    data = json.loads(script.string)
    pp = data["props"]["pageProps"]
    sd = pp["searchData"]
    ads = sd.get("ads", [])

    print(f"Total: {sd.get('total')}")
    print(f"Condition: {sd.get('human_readable_applied_condition')}")
    print(f"Filters: {json.dumps(pp.get('search', {}).get('filters', {}), indent=2)[:500]}")
    print()

    # Vérifier les 5 premières annonces
    for i, ad in enumerate(ads[:5], 1):
        loc = ad.get("location", {}) or {}
        city = loc.get("city", "?")
        cat = ad.get("category_id", "?")
        price = ad.get("price", ["?"])[0]
        title = ad.get("subject", "?")
        print(f"#{i}: [{cat}] {price}€ | {city} | {title[:60]}")


if __name__ == "__main__":
    asyncio.run(main())
