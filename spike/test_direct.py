"""Test fresh session par URL Leboncoin."""

from __future__ import annotations

import asyncio

from httpx import AsyncClient

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}

URLS = [
    "https://www.leboncoin.fr/ad/locations/2453726312",
    "https://www.leboncoin.fr/ad/locations/3212676351",
    "https://www.leboncoin.fr/ad/locations/3192615565",
    "https://www.leboncoin.fr/ad/locations/3204892981",
]


async def main() -> None:
    for url in URLS:
        async with AsyncClient(
            timeout=30,
            headers=HEADERS,
            follow_redirects=True,
        ) as c:
            try:
                resp = await c.get(url)
                has_next = "__NEXT_DATA__" in resp.text
                print(f"{resp.status_code:3d} | has___NEXT__={has_next} | {url}")
            except Exception as e:
                print(f"ERR | {url} | {e}")


if __name__ == "__main__":
    asyncio.run(main())
