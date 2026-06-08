from __future__ import annotations

import pytest

from core.tools.base import BaseTool, ToolResult
from core.tools.registry import ToolRegistry


class _DummyTool(BaseTool):
    async def run(self, input: dict[str, object]) -> ToolResult:
        return ToolResult(status="success", output=input)


@pytest.fixture
def registry() -> ToolRegistry:
    r = ToolRegistry()
    r.register(_DummyTool(name="tool_a", description="Tool A"))
    r.register(_DummyTool(name="tool_b", description="Tool B"))
    return r


def test_register_duplicate_raises(registry: ToolRegistry) -> None:
    with pytest.raises(ValueError, match="already registered"):
        registry.register(_DummyTool(name="tool_a", description="dup"))


def test_get_existing(registry: ToolRegistry) -> None:
    tool = registry.get("tool_a")
    assert tool.name == "tool_a"
    assert tool.description == "Tool A"


def test_get_unknown_raises(registry: ToolRegistry) -> None:
    with pytest.raises(KeyError, match="unknown_tool"):
        registry.get("unknown_tool")


def test_exists(registry: ToolRegistry) -> None:
    assert registry.exists("tool_a") is True
    assert registry.exists("unknown") is False


def test_list_tools(registry: ToolRegistry) -> None:
    tools = registry.list_tools()
    names = {t["name"] for t in tools}
    assert names == {"tool_a", "tool_b"}


@pytest.mark.asyncio
async def test_run_tool(registry: ToolRegistry) -> None:
    result = await registry.run_tool("tool_a", {"x": 1})
    assert result.status == "success"
    assert result.output == {"x": 1}


@pytest.mark.asyncio
async def test_run_unknown_tool_raises(registry: ToolRegistry) -> None:
    with pytest.raises(KeyError):
        await registry.run_tool("does_not_exist", {})
