from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentTask(BaseModel):
    task_id: str
    objective: str
    input_data: dict[str, Any]
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentResult(BaseModel):
    task_id: str
    agent_name: str
    status: Literal["success", "failed", "partial"]
    output: dict[str, Any]
    error: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentContext(BaseModel):
    conversation_id: str | None = None
    memory: dict[str, Any] = Field(default_factory=dict)
    shared_state: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentCapability(BaseModel):
    name: str
    description: str
    input_schema: dict[str, Any] | None = None
    output_schema: dict[str, Any] | None = None
