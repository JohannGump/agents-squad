from __future__ import annotations

from providers.mcp.base import BaseMCPClient


class MCPClientRegistry:
    def __init__(self) -> None:
        self._clients: dict[str, BaseMCPClient] = {}

    def register(self, client: BaseMCPClient) -> None:
        if client.name in self._clients:
            raise ValueError(
                f"MCP client '{client.name}' is already registered"
            )
        self._clients[client.name] = client

    def get(self, name: str) -> BaseMCPClient:
        if name not in self._clients:
            raise KeyError(f"MCP client '{name}' not found")
        return self._clients[name]

    def list_clients(self) -> list[dict[str, str]]:
        return [
            {"name": client.name} for client in self._clients.values()
        ]
