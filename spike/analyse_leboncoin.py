"""Extraction complète des données Leboncoin via __NEXT_DATA__."""

from __future__ import annotations

import asyncio
import json

from bs4 import BeautifulSoup
from httpx import AsyncClient

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9",
}

URLS = [
    "https://www.leboncoin.fr/ad/locations/3212110659",
    "https://www.leboncoin.fr/ad/locations/3186345820",
    "https://www.leboncoin.fr/ad/locations/2453726312",
]


async def extract_next_data(html: str) -> dict | None:
    soup = BeautifulSoup(html, "html.parser")
    script = soup.find("script", id="__NEXT_DATA__", type="application/json")
    if not script or not script.string:
        return None
    return json.loads(script.string)


def safe(val: any, depth: int = 2) -> str:
    if depth <= 0:
        return "..."
    if isinstance(val, dict):
        items = [f"{k}: {safe(v, depth-1)}" for k, v in list(val.items())[:10]]
        return "{" + ", ".join(items) + "}"
    if isinstance(val, list):
        items = [safe(v, depth-1) for v in val[:5]]
        return "[" + ", ".join(items) + "]"
    return str(val)[:120]


async def main() -> None:
    async with AsyncClient(timeout=30, headers=HEADERS, follow_redirects=True) as c:
        for url in URLS:
            print(f"=== {url} ===\n")
            resp = await c.get(url)
            resp.raise_for_status()
            data = await extract_next_data(resp.text)
            if not data:
                print("  __NEXT_DATA__ non trouvé\n")
                continue

            page_props = data.get("props", {}).get("pageProps", {})
            ad = page_props.get("ad", {})

            print(f"  subject       : {ad.get('subject')}")
            print(f"  category_name : {ad.get('category_name')}")
            print(f"  category_id   : {ad.get('category_id')}")
            print(f"  price         : {ad.get('price')}")
            print(f"  body          : {(ad.get('body') or '')[:150]}")

            # Location
            for loc_key in ("city_label", "city", "zipcode", "city_real", "city_display", "location", "lat", "lng"):
                if loc_key in ad:
                    print(f"  {loc_key:15s}: {ad.get(loc_key)}")

            # regions
            regions = ad.get("regions", [])
            if regions:
                for r in regions[:3]:
                    print(f"  region        : {safe(r)}")

            # Options (rooms, surface, etc.)
            print(f"  options       : {safe(ad.get('options', []))}")
            # Attributes
            print(f"  attributes    : {safe(ad.get('attributes', []))}")

            # Owner
            owner = ad.get("owner", {})
            if isinstance(owner, dict):
                print(f"  owner.name    : {owner.get('name')}")
            else:
                print(f"  owner         : {owner}")

            # Toutes les clés disponibles
            all_keys = list(ad.keys())
            print(f"  ad.keys()     : {all_keys}")
            print()


if __name__ == "__main__":
    asyncio.run(main())
