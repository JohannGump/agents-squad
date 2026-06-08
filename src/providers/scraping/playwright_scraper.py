from __future__ import annotations

import base64
from typing import Any

from bs4 import BeautifulSoup

from providers.scraping.base import BaseScraperProvider, ScrapingQuery, ScrapingResult

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)
DEFAULT_TIMEOUT_MS = 30_000
DEFAULT_VIEWPORT = {"width": 1280, "height": 720}


class PlaywrightScraperProvider(BaseScraperProvider):
    def __init__(
        self,
        name: str = "playwright_scraper",
        description: str = "Scraper using Playwright with JavaScript support",
        user_agent: str = DEFAULT_USER_AGENT,
        viewport: dict[str, int] | None = None,
        timeout_ms: int = DEFAULT_TIMEOUT_MS,
        headless: bool = True,
    ) -> None:
        super().__init__(name=name, description=description)
        self._user_agent = user_agent
        self._viewport = viewport or DEFAULT_VIEWPORT
        self._timeout_ms = timeout_ms
        self._headless = headless

    async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
        url = query.url or self._build_search_url(query.query)
        html = await self._fetch_html(url)
        soup = BeautifulSoup(html, "html.parser")
        return self._parse_search_results(soup, url)

    async def fetch(
        self,
        url: str,
        **kwargs: Any,
    ) -> ScrapingResult:
        from playwright.async_api import async_playwright

        wait_for: str | None = kwargs.get("wait_for_selector")
        screenshot: bool = kwargs.get("screenshot", False)
        js_enabled: bool = kwargs.get("js_enabled", True)

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=self._headless)
            context = await browser.new_context(
                user_agent=self._user_agent,
                viewport=self._viewport,  # type: ignore[arg-type]
                java_script_enabled=js_enabled,
            )
            page = await context.new_page()

            try:
                await page.goto(url, timeout=self._timeout_ms, wait_until="networkidle")

                if wait_for:
                    await page.wait_for_selector(
                        wait_for,
                        timeout=self._timeout_ms,
                    )

                html = await page.content()
                title = await page.title()
                text = await page.evaluate(
                    "document.body?.innerText ?? ''",
                )

                screenshot_b64: str | None = None
                if screenshot:
                    raw = await page.screenshot(full_page=True)
                    screenshot_b64 = base64.b64encode(raw).decode()

            except Exception as exc:
                await browser.close()
                raise RuntimeError(f"Playwright fetch failed for {url}: {exc}") from exc

            await browser.close()

        data: dict[str, Any] = {}
        if screenshot_b64:
            data["screenshot_b64"] = screenshot_b64

        return ScrapingResult(
            source=self.name,
            url=url,
            title=title,
            content=text,
            html=html,
            data=data,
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

    async def _fetch_html(self, url: str) -> str:
        from playwright.async_api import async_playwright

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=self._headless)
            context = await browser.new_context(
                user_agent=self._user_agent,
                viewport=self._viewport,  # type: ignore[arg-type]
            )
            page = await context.new_page()
            try:
                await page.goto(url, timeout=self._timeout_ms, wait_until="networkidle")
                html = await page.content()
            except Exception as exc:
                await browser.close()
                raise RuntimeError(
                    f"Playwright navigation failed for {url}: {exc}"
                ) from exc
            await browser.close()

        return html

    def _parse_search_results(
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
