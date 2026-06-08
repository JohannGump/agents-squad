from __future__ import annotations

import abc
from typing import TYPE_CHECKING, Any

from .schemas import AgentCapability, AgentContext, AgentResult, AgentTask

if TYPE_CHECKING:
    from core.memory.base import BaseMemory
    from core.models.base import BaseLLMClient
    from core.skills.registry import SkillRegistry
    from core.tools.registry import ToolRegistry


class BaseAgent(abc.ABC):
    def __init__(
        self,
        name: str,
        description: str,
        llm_client: BaseLLMClient,
        memory_provider: BaseMemory,
        tool_registry: ToolRegistry | None = None,
        skill_registry: SkillRegistry | None = None,
    ) -> None:
        self.name = name
        self.description = description
        self.llm_client = llm_client
        self.memory_provider = memory_provider
        self.tool_registry = tool_registry
        self.skill_registry = skill_registry

    async def run(self, task: AgentTask, context: AgentContext) -> AgentResult:
        self.validate_task(task)
        try:
            return await self.execute(task, context)
        except Exception as exc:
            return AgentResult(
                task_id=task.task_id,
                agent_name=self.name,
                status="failed",
                output={},
                error=str(exc),
            )

    def validate_task(self, task: AgentTask) -> None:
        if not task.task_id or not task.objective:
            raise ValueError("task_id and objective are required")

    @abc.abstractmethod
    async def execute(self, task: AgentTask, context: AgentContext) -> AgentResult:
        ...

    def get_capabilities(self) -> list[AgentCapability]:
        return [
            AgentCapability(
                name=self.name,
                description=self.description,
            )
        ]
