from __future__ import annotations

import abc
from typing import Any, Literal

from pydantic import BaseModel, Field


class SkillResult(BaseModel):
    status: Literal["success", "failed"]
    output: dict[str, Any]
    error: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class BaseSkill(abc.ABC):
    def __init__(self, name: str, description: str) -> None:
        self.name = name
        self.description = description

    @abc.abstractmethod
    async def run(
        self,
        input: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> SkillResult:
        ...
