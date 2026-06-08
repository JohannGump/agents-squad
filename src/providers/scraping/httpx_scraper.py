from __future__ import annotations

from typing import Any

from bs4 import BeautifulSoup
from httpx import AsyncClient, HTTPStatusError, RequestError, Timeout

from providers.scraping.base import BaseScraperProvider, ScrapingQuery, ScrapingResult

DEFAULT_TIMEOUT = 30.0
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)
DEFAULT_HEADERS = {
    "User-Agent": DEFAULT_USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
}


class HttpxScraperProvider(BaseScraperProvider):
    def __init__(
        self,
        name: str = "httpx_scraper",
        description: str = "Scraper using httpx and BeautifulSoup",
        timeout: float = DEFAULT_TIMEOUT,
        user_agent: str = DEFAULT_USER_AGENT,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(name=name, description=description)
        self._timeout = timeout
        self._headers = {
            **DEFAULT_HEADERS,
            "User-Agent": user_agent,
            **(headers or {}),
        }

    async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
        url = query.url or self._build_search_url(query.query)
        html = await self._fetch_html(url, params=query.filters)
        soup = BeautifulSoup(html, "html.parser")
        return self._parse_listing_results(soup, url)

    async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
        html = await self._fetch_html(url, params=kwargs or None)
        soup = BeautifulSoup(html, "html.parser")

        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else None

        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True)

        links = [
            a.get("href")
            for a in soup.find_all("a", href=True)
            if a.get("href")
        ]

        return ScrapingResult(
            source=self.name,
            url=url,
            title=title,
            content=text,
            html=html,
            data={"links": links},
        )

    async def extract(
        self,
        content: str,
        schema: type[Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        soup = BeautifulSoup(content, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else None

        text = soup.get_text(separator="\n", strip=True)

        links = [
            a.get("href")
            for a in soup.find_all("a", href=True)
            if a.get("href")
        ]

        result: dict[str, Any] = {
            "title": title,
            "text": text,
            "links": links,
            "word_count": len(text.split()),
        }

        return result

    def _build_search_url(self, query: str) -> str:
        import urllib.parse

        return f"https://www.google.com/search?q={urllib.parse.quote(query)}"

    async def _fetch_html(
        self,
        url: str,
        params: dict[str, Any] | None = None,
    ) -> str:
        async with AsyncClient(
            timeout=Timeout(self._timeout),
            headers=self._headers,
            follow_redirects=True,
        ) as client:
            try:
                response = await client.get(url, params=params)
                response.raise_for_status()
                return response.text
            except HTTPStatusError as exc:
                raise RuntimeError(
                    f"HTTP {exc.response.status_code} fetching {url}: {exc}"
                ) from exc
            except RequestError as exc:
                raise RuntimeError(
                    f"Request failed for {url}: {exc}"
                ) from exc

    def _parse_listing_results(
        self,
        soup: BeautifulSoup,
        source_url: str,
    ) -> list[ScrapingResult]:
        results: list[ScrapingResult] = []
        for link in soup.find_all("a", href=True):
            href: str = link.get("href", "")
            if href.startswith("/url?q="):
                actual_url = href.split("/url?q=")[1].split("&")[0]
                title = link.get_text(strip=True)
                if title and actual_url.startswith("http"):
                    results.append(
                        ScrapingResult(
                            source=self.name,
                            url=actual_url,
                            title=title,
                        )
                    )
        return results
