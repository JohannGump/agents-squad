from __future__ import annotations

import abc
from typing import Any


class MemoryProvider(abc.ABC):
    @abc.abstractmethod
    async def get(self, key: str) -> Any:
        ...

    @abc.abstractmethod
    async def set(self, key: str, value: Any) -> None:
        ...

    @abc.abstractmethod
    async def delete(self, key: str) -> None:
        ...

    @abc.abstractmethod
    async def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        ...

    @abc.abstractmethod
    async def clear(self) -> None:
        ...
