from __future__ import annotations

import pytest

from providers.memory.in_memory import InMemoryMemoryProvider


@pytest.fixture
async def memory() -> InMemoryMemoryProvider:
    m = InMemoryMemoryProvider()
    await m.set("key_a", "value_a")
    await m.set("key_b", {"nested": "data"})
    await m.set("key_c", 42)
    return m


@pytest.mark.asyncio
async def test_get_existing(memory: InMemoryMemoryProvider) -> None:
    val = await memory.get("key_a")
    assert val == "value_a"


@pytest.mark.asyncio
async def test_get_missing(memory: InMemoryMemoryProvider) -> None:
    val = await memory.get("nonexistent")
    assert val is None


@pytest.mark.asyncio
async def test_set_and_get() -> None:
    m = InMemoryMemoryProvider()
    await m.set("foo", "bar")
    assert await m.get("foo") == "bar"


@pytest.mark.asyncio
async def test_delete(memory: InMemoryMemoryProvider) -> None:
    await memory.delete("key_a")
    assert await memory.get("key_a") is None


@pytest.mark.asyncio
async def test_delete_missing_does_not_raise(
    memory: InMemoryMemoryProvider,
) -> None:
    await memory.delete("nonexistent")


@pytest.mark.asyncio
async def test_search_finds_by_value(memory: InMemoryMemoryProvider) -> None:
    results = await memory.search("nested")
    assert len(results) == 1
    assert results[0]["key"] == "key_b"


@pytest.mark.asyncio
async def test_search_respects_limit(memory: InMemoryMemoryProvider) -> None:
    results = await memory.search("a", limit=1)
    assert len(results) == 1


@pytest.mark.asyncio
async def test_clear(memory: InMemoryMemoryProvider) -> None:
    await memory.clear()
    assert await memory.get("key_a") is None
    assert await memory.get("key_b") is None
    assert await memory.get("key_c") is None
