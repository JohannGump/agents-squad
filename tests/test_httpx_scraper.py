from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import HTTPStatusError, RequestError, Response

from providers.scraping.httpx_scraper import HttpxScraperProvider
from providers.scraping.base import ScrapingQuery

SAMPLE_HTML = """
<html>
<head><title>Test Page</title></head>
<body>
  <h1>Hello</h1>
  <p>Some content here.</p>
  <a href="/url?q=https://example.com/listing-1&sa=U">Nice flat</a>
  <a href="/url?q=https://example.com/listing-2&sa=U">Big house</a>
  <a href="#local">Skip me</a>
</body>
</html>
"""


@pytest.fixture
def provider() -> HttpxScraperProvider:
    return HttpxScraperProvider()


@pytest.mark.asyncio
async def test_fetch_returns_scraping_result(provider: HttpxScraperProvider) -> None:
    mock_client = AsyncMock()
    mock_response = AsyncMock()
    mock_response.text = SAMPLE_HTML
    mock_response.raise_for_status = MagicMock()
    mock_client.__aenter__.return_value.get.return_value = mock_response

    with patch(
        "providers.scraping.httpx_scraper.AsyncClient",
        return_value=mock_client,
    ):
        result = await provider.fetch("https://example.com")

    assert result.source == "httpx_scraper"
    assert result.url == "https://example.com"
    assert result.title == "Test Page"
    assert "Some content here" in result.content
    assert len(result.data.get("links", [])) == 3


@pytest.mark.asyncio
async def test_fetch_title_optional(provider: HttpxScraperProvider) -> None:
    html_no_title = "<html><body><p>No title</p></body></html>"
    mock_client = AsyncMock()
    mock_response = AsyncMock()
    mock_response.text = html_no_title
    mock_response.raise_for_status = MagicMock()
    mock_client.__aenter__.return_value.get.return_value = mock_response

    with patch(
        "providers.scraping.httpx_scraper.AsyncClient",
        return_value=mock_client,
    ):
        result = await provider.fetch("https://example.com")

    assert result.title is None
    assert result.content == "No title"


@pytest.mark.asyncio
async def test_fetch_raises_on_http_error(provider: HttpxScraperProvider) -> None:
    mock_client = AsyncMock()
    mock_response = AsyncMock(spec=Response)
    mock_response.status_code = 404
    mock_response.raise_for_status.side_effect = HTTPStatusError(
        "Not Found", request=AsyncMock(), response=mock_response,
    )
    mock_client.__aenter__.return_value.get.return_value = mock_response

    with patch(
        "providers.scraping.httpx_scraper.AsyncClient",
        return_value=mock_client,
    ):
        with pytest.raises(RuntimeError, match="HTTP 404"):
            await provider.fetch("https://example.com/404")


@pytest.mark.asyncio
async def test_fetch_raises_on_network_error(
    provider: HttpxScraperProvider,
) -> None:
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.get.side_effect = RequestError(
        "Connection refused",
    )

    with patch(
        "providers.scraping.httpx_scraper.AsyncClient",
        return_value=mock_client,
    ):
        with pytest.raises(RuntimeError, match="Request failed"):
            await provider.fetch("https://example.com")


@pytest.mark.asyncio
async def test_extract_returns_structured_data(
    provider: HttpxScraperProvider,
) -> None:
    result = await provider.extract(SAMPLE_HTML)

    assert result["title"] == "Test Page"
    assert "Some content here" in result["text"]
    assert len(result["links"]) == 3
    assert result["word_count"] > 0


@pytest.mark.asyncio
async def test_extract_strips_scripts(provider: HttpxScraperProvider) -> None:
    html_with_script = """
    <html><head><title>Page</title></head>
    <body>
      <script>alert('x')</script>
      <p>Real content</p>
    </body></html>
    """
    result = await provider.extract(html_with_script)
    assert "alert" not in result["text"]
    assert "Real content" in result["text"]


@pytest.mark.asyncio
async def test_search_uses_custom_url(provider: HttpxScraperProvider) -> None:
    mock_client = AsyncMock()
    mock_response = AsyncMock()
    mock_response.text = SAMPLE_HTML
    mock_response.raise_for_status = MagicMock()
    mock_client.__aenter__.return_value.get.return_value = mock_response

    query = ScrapingQuery(
        query="flats",
        url="https://custom-site.com/search",
    )

    with patch(
        "providers.scraping.httpx_scraper.AsyncClient",
        return_value=mock_client,
    ):
        results = await provider.search(query)

    assert len(results) == 2
    assert results[0].url == "https://example.com/listing-1"
    assert results[1].url == "https://example.com/listing-2"


@pytest.mark.asyncio
async def test_search_without_url_uses_google(
    provider: HttpxScraperProvider,
) -> None:
    mock_client = AsyncMock()
    mock_response = AsyncMock()
    mock_response.text = SAMPLE_HTML
    mock_response.raise_for_status = MagicMock()
    mock_client.__aenter__.return_value.get.return_value = mock_response

    query = ScrapingQuery(query="appartement Paris")

    with patch(
        "providers.scraping.httpx_scraper.AsyncClient",
        return_value=mock_client,
    ):
        results = await provider.search(query)

    assert len(results) == 2
