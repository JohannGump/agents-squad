from __future__ import annotations

import json
from typing import Any

from bs4 import BeautifulSoup

from providers.scraping.base import BaseScraperProvider, ScrapingQuery
from providers.scraping.composite_scraper import CompositeScraperProvider
from squads.real_estate.schemas import RealEstateListing, RealEstateSearchCriteria

LEBONCOIN_BASE = "https://www.leboncoin.fr"


class LeboncoinProvider:
    def __init__(self, scraper: BaseScraperProvider | None = None) -> None:
        self._scraper = scraper or CompositeScraperProvider([])

    async def search(
        self,
        criteria: RealEstateSearchCriteria,
    ) -> list[RealEstateListing]:
        search_url = self._build_search_url(criteria)
        html = await self._fetch_page(search_url)
        if not html:
            return []

        return await self._parse_listings_from_search(html, criteria)

    async def fetch_detail(
        self,
        url: str,
    ) -> RealEstateListing | None:
        html = await self._fetch_page(url)
        if not html:
            return None
        return self._parse_detail_page(url, html)

    def _build_search_url(self, criteria: RealEstateSearchCriteria) -> str:
        category = self._map_property_type(criteria.property_type)
        params: list[str] = [f"category={category}"]

        if criteria.city:
            params.append(f"locations={criteria.city}")
        if criteria.max_price is not None:
            params.append(f"price=max-{int(criteria.max_price)}")
        if criteria.min_surface_m2 is not None:
            params.append(f"square=max-{int(criteria.min_surface_m2)}")
        if criteria.min_rooms is not None:
            params.append(f"rooms=max-{criteria.min_rooms}")
        if criteria.keywords:
            params.append(f"text={','.join(criteria.keywords)}")

        qs = "&".join(params)
        return f"{LEBONCOIN_BASE}/recherche?{qs}"

    async def _fetch_page(self, url: str) -> str:
        result = await self._scraper.fetch(url)
        html = result.html or result.content or ""
        return html

    @staticmethod
    def _extract_next_data(html: str) -> dict[str, Any] | None:
        soup = BeautifulSoup(html, "html.parser")
        script = soup.find("script", id="__NEXT_DATA__", type="application/json")
        if not script or not script.string:
            return None
        try:
            return json.loads(script.string)
        except json.JSONDecodeError:
            return None

    async def _parse_listings_from_search(
        self,
        html: str,
        criteria: RealEstateSearchCriteria,
    ) -> list[RealEstateListing]:
        data = self._extract_next_data(html)
        if data is not None:
            ads = (
                data.get("props", {})
                .get("pageProps", {})
                .get("searchData", {})
                .get("ads", [])
            )
            return [self._listing_from_search_ad(ad) for ad in ads if ad.get("list_id")]

        urls = self._extract_listing_urls(html)
        listings: list[RealEstateListing] = []
        for url in urls:
            try:
                detail_html = await self._fetch_page(url)
            except Exception:
                continue
            if detail_html:
                parsed = self._parse_detail_page(url, detail_html)
                if parsed:
                    listings.append(parsed)
        return listings

    def _listing_from_search_ad(self, ad: dict[str, Any]) -> RealEstateListing:
        location = ad.get("location", {}) or {}
        price_raw = ad.get("price")
        price = float(price_raw[0]) if isinstance(price_raw, list) and price_raw else None
        square: float | None = None
        rooms: int | None = None
        for attr in ad.get("attributes", []):
            if isinstance(attr, dict):
                key = attr.get("key")
                val = attr.get("value")
                if key == "square" and val is not None:
                    try:
                        square = float(val)
                    except (ValueError, TypeError):
                        pass
                elif key == "rooms" and val is not None:
                    try:
                        rooms = int(val)
                    except (ValueError, TypeError):
                        pass

        return RealEstateListing(
            source="leboncoin",
            title=ad.get("subject") or "",
            url=ad.get("url") or "",
            city=location.get("city"),
            price=price,
            surface_m2=square,
            rooms=rooms,
            raw_data={"list_id": ad.get("list_id")},
        )

    def _parse_detail_page(
        self,
        url: str,
        html: str,
    ) -> RealEstateListing | None:
        if not html:
            return None

        data = self._extract_next_data(html)
        if data is not None:
            ad = (
                data.get("props", {})
                .get("pageProps", {})
                .get("ad", {})
            )
            if ad.get("subject"):
                return self._listing_from_detail_ad(url, ad)

        soup = BeautifulSoup(html, "html.parser")
        title = self._extract_title_fallback(soup)
        if not title:
            return None

        return RealEstateListing(
            source="leboncoin",
            title=title,
            url=url,
            raw_data={"html_snippet": html[:500]},
        )

    def _listing_from_detail_ad(
        self,
        url: str,
        ad: dict[str, Any],
    ) -> RealEstateListing:
        location = ad.get("location", {}) or {}
        price_raw = ad.get("price")
        price = float(price_raw[0]) if isinstance(price_raw, list) and price_raw else None
        body = ad.get("body")
        owner = ad.get("owner", {}) or {}
        owner_name = owner.get("name") if isinstance(owner, dict) else None

        square: float | None = None
        rooms: int | None = None
        for attr in ad.get("attributes", []):
            if isinstance(attr, dict):
                key = attr.get("key")
                val = attr.get("value")
                if key == "square" and val is not None:
                    try:
                        square = float(val)
                    except (ValueError, TypeError):
                        pass
                elif key == "rooms" and val is not None:
                    try:
                        rooms = int(val)
                    except (ValueError, TypeError):
                        pass

        city_label = location.get("city_label") or location.get("city") or None

        return RealEstateListing(
            source="leboncoin",
            title=ad.get("subject") or "",
            url=url,
            address=city_label,
            city=location.get("city"),
            price=price,
            surface_m2=square,
            rooms=rooms,
            contact_name=owner_name,
            description=body,
            raw_data={"list_id": ad.get("list_id")},
        )

    def _extract_listing_urls(self, html: str) -> list[str]:
        if not html:
            return []
        soup = BeautifulSoup(html, "html.parser")
        urls: list[str] = []
        for a in soup.find_all("a", href=True):
            href: str = a["href"]
            if href.startswith("/annonces/") or href.startswith("/ad/"):
                full_url = f"{LEBONCOIN_BASE}{href}"
                if full_url not in urls:
                    urls.append(full_url)
        return urls

    @staticmethod
    def _extract_title_fallback(soup: BeautifulSoup) -> str | None:
        title_tag = soup.find("title")
        if title_tag:
            text = title_tag.get_text(strip=True)
            if text:
                return text
        h1 = soup.find("h1")
        if h1:
            text = h1.get_text(strip=True)
            if text:
                return text
        meta = soup.find("meta", property="og:title")
        if meta and meta.get("content"):
            return str(meta["content"])
        return None

    @staticmethod
    def _map_property_type(property_type: str | None) -> str:
        mapping: dict[str, str] = {
            "apartment": "10",
            "house": "9",
            "studio": "10",
            "loft": "10",
            "duplex": "10",
            "penthouse": "10",
            "ground": "9",
            "parking": "3",
            "land": "1",
        }
        if property_type and property_type.lower() in mapping:
            return mapping[property_type.lower()]
        return "10"
