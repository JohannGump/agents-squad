from __future__ import annotations

from typing import Any

from core.memory.base import MemoryProvider


class InMemoryMemoryProvider(MemoryProvider):
    def __init__(self) -> None:
        self._store: dict[str, Any] = {}

    async def get(self, key: str) -> Any:
        return self._store.get(key)

    async def set(self, key: str, value: Any) -> None:
        self._store[key] = value

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    async def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for key, value in self._store.items():
            if len(results) >= limit:
                break
            if query.lower() in str(value).lower():
                results.append({"key": key, "value": value})
        return results

    async def clear(self) -> None:
        self._store.clear()
