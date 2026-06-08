"""
Spike : scrapes a Leboncoin listing detail page.

Usage:
    python3 spike_detail.py "https://www.leboncoin.fr/annonces/..."

Requires: httpx, beautifulsoup4
"""

from __future__ import annotations

import argparse
import re
import sys
from typing import Any

from bs4 import BeautifulSoup
from httpx import AsyncClient, HTTPStatusError, RequestError, Timeout

DEFAULT_TIMEOUT = 30.0

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]


def extract_detail(html: str, url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")

    result: dict[str, Any] = {
        "url": url,
        "title": None,
        "price": None,
        "surface_m2": None,
        "rooms": None,
        "city": None,
        "address": None,
        "description": None,
        "seller_name": None,
        "seller_phone": None,
        "seller_email": None,
        "json_ld": None,
        "data_test_id": {},
    }

    # Title
    title_tag = soup.find("title")
    if title_tag:
        result["title"] = title_tag.get_text(strip=True)
    if not result["title"]:
        meta = soup.find("meta", property="og:title")
        if meta and meta.get("content"):
            result["title"] = str(meta["content"])

    # Extract by data-test-id attributes (Leboncoin's structured data)
    for tag in soup.find_all(attrs={"data-test-id": True}):
        test_id = tag["data-test-id"]
        text = tag.get_text(strip=True)
        result["data_test_id"][test_id] = text

    # Price
    result["price"] = result["data_test_id"].get("price")
    if not result["price"]:
        for cls in ("price", "prix", "amount"):
            tag = soup.find(class_=re.compile(cls, re.I))
            if tag:
                text = tag.get_text(strip=True)
                match = re.search(r"(\d[\d\s]*\d)", text.replace("\xa0", " "))
                if match:
                    result["price"] = match.group(1).replace(" ", "")
                    break

    # Surface
    result["surface_m2"] = result["data_test_id"].get("surface")
    if not result["surface_m2"]:
        for cls in ("surface", "area", "square", "superficie"):
            tag = soup.find(class_=re.compile(cls, re.I))
            if tag:
                text = tag.get_text(strip=True)
                match = re.search(r"(\d[\d]*)\s*m", text)
                if match:
                    result["surface_m2"] = match.group(1)
                    break

    # Rooms
    result["rooms"] = result["data_test_id"].get("rooms")
    if not result["rooms"]:
        for cls in ("rooms", "pieces", "chambres"):
            tag = soup.find(class_=re.compile(cls, re.I))
            if tag:
                text = tag.get_text(strip=True)
                match = re.search(r"(\d+)", text)
                if match:
                    result["rooms"] = int(match.group(1))
                    break

    # Location
    result["city"] = result["data_test_id"].get("location")
    if not result["city"]:
        for cls in ("city", "ville", "location", "localisation"):
            tag = soup.find(class_=re.compile(cls, re.I))
            if tag:
                text = tag.get_text(strip=True)
                if text:
                    result["city"] = text
                    break

    # Full address
    for cls in ("address", "adresse"):
        tag = soup.find(class_=re.compile(cls, re.I))
        if tag:
            text = tag.get_text(strip=True)
            if text:
                result["address"] = text
                break

    # Description
    result["description"] = result["data_test_id"].get("description")
    if not result["description"]:
        for cls in ("description", "content", "desc"):
            tag = soup.find(class_=re.compile(cls, re.I))
            if tag:
                text = tag.get_text(strip=True)
                if text:
                    result["description"] = text
                    break

    # Seller
    result["seller_name"] = result["data_test_id"].get("seller_name")
    if not result["seller_name"]:
        for cls in ("seller", "contact", "vendeur", "nom"):
            tag = soup.find(class_=re.compile(cls, re.I))
            if tag:
                text = tag.get_text(strip=True)
                if text and len(text) < 100:
                    result["seller_name"] = text
                    break

    # Phone (usually hidden behind click)
    for cls in ("phone", "tel", "telephone"):
        tag = soup.find(class_=re.compile(cls, re.I))
        if tag:
            text = tag.get_text(strip=True).replace(" ", "").replace(".", "")
            if re.match(r"0\d{9}", text):
                result["seller_phone"] = text
                break

    # Email
    mailto = soup.find("a", href=re.compile(r"^mailto:"))
    if mailto:
        email = mailto["href"].replace("mailto:", "").strip()
        if email:
            result["seller_email"] = email

    # JSON-LD structured data
    for script in soup.find_all("script", type="application/ld+json"):
        import json

        try:
            data = json.loads(script.string)
            result["json_ld"] = data
            break
        except (json.JSONDecodeError, TypeError):
            continue

    return result


async def fetch_detail(url: str) -> dict[str, Any] | None:
    import random

    headers = {"User-Agent": random.choice(USER_AGENTS)}

    async with AsyncClient(timeout=Timeout(DEFAULT_TIMEOUT), headers=headers, follow_redirects=True) as client:
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            html = resp.text
        except HTTPStatusError as exc:
            print(f"[!] HTTP error: {exc}", file=sys.stderr)
            return None
        except RequestError as exc:
            print(f"[!] Network error: {exc}", file=sys.stderr)
            return None

    result = extract_detail(html, url)

    print(f"[*] Title:       {result['title']}")
    print(f"[*] Price:       {result['price']}")
    print(f"[*] Surface:     {result['surface_m2']}")
    print(f"[*] Rooms:       {result['rooms']}")
    print(f"[*] City:        {result['city']}")
    print(f"[*] Address:     {result['address']}")
    print(f"[*] Description: {result['description'][:100] if result['description'] else None}...")
    print(f"[*] Seller:      {result['seller_name']}")
    print(f"[*] Phone:       {result['seller_phone']}")
    print(f"[*] Email:       {result['seller_email']}")
    print(f"[*] JSON-LD:     {'yes' if result['json_ld'] else 'no'}")

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Spike: scrape Leboncoin listing detail")
    parser.add_argument("url", help="Full URL of the listing")
    args = parser.parse_args()

    import asyncio

    result = asyncio.run(fetch_detail(args.url))
    if result is None:
        sys.exit(1)


if __name__ == "__main__":
    main()
