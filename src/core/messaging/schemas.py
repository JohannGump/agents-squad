from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class MessageType(StrEnum):
    TASK = "task"
    RESULT = "result"
    ERROR = "error"
    EVENT = "event"


class AgentMessage(BaseModel):
    sender: str
    receiver: str
    message_type: MessageType
    payload: dict[str, Any]
    metadata: dict[str, Any] = Field(default_factory=dict)


class MessageEnvelope(BaseModel):
    message_id: str
    conversation_id: str | None = None
    message: AgentMessage
    created_at: datetime = Field(default_factory=datetime.now)
