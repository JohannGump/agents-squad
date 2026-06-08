from __future__ import annotations

import uuid
from datetime import datetime

from core.messaging.schemas import AgentMessage, MessageEnvelope


class MessageBus:
    def __init__(self) -> None:
        self._messages: list[MessageEnvelope] = []

    async def publish(self, message: AgentMessage) -> MessageEnvelope:
        envelope = MessageEnvelope(
            message_id=uuid.uuid4().hex,
            message=message,
            created_at=datetime.now(),
        )
        self._messages.append(envelope)
        return envelope

    async def get_messages(self, receiver: str) -> list[MessageEnvelope]:
        return [
            m for m in self._messages if m.message.receiver == receiver
        ]

    async def clear(self) -> None:
        self._messages.clear()
