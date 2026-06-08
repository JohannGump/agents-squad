from __future__ import annotations

import abc
from typing import Any


class BaseMCPClient(abc.ABC):
    def __init__(self, name: str) -> None:
        self.name = name

    @abc.abstractmethod
    async def list_tools(self) -> list[dict[str, Any]]:
        ...

    @abc.abstractmethod
    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        ...
