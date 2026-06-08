"""
Spike : scrapes Leboncoin search results page and extracts listing URLs.

Usage:
    python3 spike_search.py "appartement Paris" --max 10

Requires: httpx, beautifulsoup4
"""

from __future__ import annotations

import argparse
import sys
import time
from typing import Any

from bs4 import BeautifulSoup
from httpx import AsyncClient, HTTPStatusError, RequestError, Timeout

DEFAULT_TIMEOUT = 30.0
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

LEBONCOIN_BASE = "https://www.leboncoin.fr"


def build_search_url(
    query: str,
    category: str = "10",
    max_price: int | None = None,
    min_rooms: int | None = None,
) -> str:
    params: list[str] = [f"text={query}", f"category={category}"]
    if max_price is not None:
        params.append(f"price=max-{max_price}")
    if min_rooms is not None:
        params.append(f"rooms=max-{min_rooms}")
    return f"{LEBONCOIN_BASE}/recherche?{'&'.join(params)}"


def extract_listing_urls(html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    urls: list[str] = []
    for a in soup.find_all("a", href=True):
        href: str = a["href"]
        if href.startswith("/annonces/") or href.startswith("/ad/"):
            full = f"{LEBONCOIN_BASE}{href}"
            if full not in urls:
                urls.append(full)
    return urls


def extract_listing_data(html: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    items: list[dict[str, Any]] = []

    for article in soup.find_all(["article", "div"], class_=lambda c: c and "ad" in c.lower()):
        link = article.find("a", href=True)
        if not link:
            continue

        url = link["href"]
        if not url.startswith("/annonces/") and not url.startswith("/ad/"):
            continue

        title_tag = link.find(["h2", "h3", "span"], class_=lambda c: c and "title" in c.lower())
        price_tag = article.find(
            ["span", "div"],
            class_=lambda c: c and ("price" in c.lower() or "prix" in c.lower()),
        )

        item: dict[str, Any] = {
            "url": f"{LEBONCOIN_BASE}{url}",
            "title": title_tag.get_text(strip=True) if title_tag else link.get_text(strip=True),
            "price_raw": price_tag.get_text(strip=True) if price_tag else None,
        }
        items.append(item)

    return items


async def search(
    query: str,
    max_results: int = 10,
    max_price: int | None = None,
    min_rooms: int | None = None,
) -> list[dict[str, Any]]:
    url = build_search_url(query, max_price=max_price, min_rooms=min_rooms)
    print(f"[*] Searching: {url}", file=sys.stderr)

    import random

    headers = {"User-Agent": random.choice(USER_AGENTS)}

    async with AsyncClient(timeout=Timeout(DEFAULT_TIMEOUT), headers=headers, follow_redirects=True) as client:
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            html = resp.text
        except HTTPStatusError as exc:
            print(f"[!] HTTP error: {exc}", file=sys.stderr)
            return []
        except RequestError as exc:
            print(f"[!] Network error: {exc}", file=sys.stderr)
            return []

    urls = extract_listing_urls(html)
    print(f"[*] Found {len(urls)} listing URLs", file=sys.stderr)

    data = extract_listing_data(html)
    print(f"[*] Extracted {len(data)} structured listings", file=sys.stderr)

    results = data[:max_results] if max_results else data

    for item in results:
        print(f"  - {item['title']}")
        print(f"    URL: {item['url']}")
        if item["price_raw"]:
            print(f"    Price: {item['price_raw']}")
        print()

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Spike: scrape Leboncoin search results")
    parser.add_argument("query", help="Search query (e.g. 'appartement Paris')")
    parser.add_argument("--max", type=int, default=10, help="Max results")
    parser.add_argument("--max-price", type=int, help="Max price filter")
    parser.add_argument("--min-rooms", type=int, help="Min rooms filter")
    args = parser.parse_args()

    import asyncio

    results = asyncio.run(
        search(
            query=args.query,
            max_results=args.max,
            max_price=args.max_price,
            min_rooms=args.min_rooms,
        ),
    )

    print(f"\n[*] Total: {len(results)} results", file=sys.stderr)


if __name__ == "__main__":
    main()
