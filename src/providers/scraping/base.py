from __future__ import annotations

import abc
from typing import Any

from pydantic import BaseModel, Field


class ScrapingQuery(BaseModel):
    query: str
    url: str | None = None
    filters: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ScrapingResult(BaseModel):
    source: str
    url: str
    title: str | None = None
    content: str | None = None
    html: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class BaseScraperProvider(abc.ABC):
    def __init__(self, name: str, description: str) -> None:
        self.name = name
        self.description = description

    @abc.abstractmethod
    async def search(self, query: ScrapingQuery) -> list[ScrapingResult]:
        ...

    @abc.abstractmethod
    async def fetch(self, url: str, **kwargs: Any) -> ScrapingResult:
        ...

    @abc.abstractmethod
    async def extract(
        self,
        content: str,
        schema: type[BaseModel] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        ...
