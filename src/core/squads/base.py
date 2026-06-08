from __future__ import annotations

import abc
from typing import Any

from core.agents.base import BaseAgent
from core.agents.schemas import AgentResult, AgentTask
from core.memory.base import MemoryProvider


class BaseSquad(abc.ABC):
    def __init__(
        self,
        name: str,
        description: str,
        memory_provider: MemoryProvider | None = None,
    ) -> None:
        self.name = name
        self.description = description
        self.agents: dict[str, BaseAgent] = {}
        self.memory_provider = memory_provider
        self.shared_state: dict[str, Any] = {}

    def register_agent(self, agent: BaseAgent) -> None:
        if agent.name in self.agents:
            raise ValueError(f"Agent '{agent.name}' is already registered")
        self.agents[agent.name] = agent

    def get_agent(self, name: str) -> BaseAgent:
        if name not in self.agents:
            raise KeyError(f"Agent '{name}' not found")
        return self.agents[name]

    def has_agent(self, name: str) -> bool:
        return name in self.agents

    def list_agents(self) -> list[dict[str, str]]:
        return [
            {"name": agent.name, "description": agent.description}
            for agent in self.agents.values()
        ]

    @abc.abstractmethod
    async def run(self, initial_task: AgentTask) -> AgentResult:
        ...
