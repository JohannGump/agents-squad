from __future__ import annotations

import pytest

from core.messaging.bus import MessageBus
from core.messaging.schemas import AgentMessage, MessageType


@pytest.fixture
async def bus() -> MessageBus:
    return MessageBus()


@pytest.mark.asyncio
async def test_publish_returns_envelope(bus: MessageBus) -> None:
    msg = AgentMessage(
        sender="alice",
        receiver="bob",
        message_type=MessageType.TASK,
        payload={"task": "hello"},
    )
    envelope = await bus.publish(msg)

    assert envelope.message_id
    assert envelope.message.sender == "alice"
    assert envelope.message.receiver == "bob"


@pytest.mark.asyncio
async def test_get_messages_by_receiver(bus: MessageBus) -> None:
    await bus.publish(
        AgentMessage(
            sender="alice",
            receiver="bob",
            message_type=MessageType.TASK,
            payload={},
        ),
    )
    await bus.publish(
        AgentMessage(
            sender="alice",
            receiver="charlie",
            message_type=MessageType.EVENT,
            payload={},
        ),
    )

    bob_msgs = await bus.get_messages("bob")
    assert len(bob_msgs) == 1
    assert bob_msgs[0].message.receiver == "bob"

    charlie_msgs = await bus.get_messages("charlie")
    assert len(charlie_msgs) == 1


@pytest.mark.asyncio
async def test_get_messages_empty_for_unknown(bus: MessageBus) -> None:
    msgs = await bus.get_messages("unknown")
    assert msgs == []


@pytest.mark.asyncio
async def test_clear(bus: MessageBus) -> None:
    await bus.publish(
        AgentMessage(
            sender="alice",
            receiver="bob",
            message_type=MessageType.TASK,
            payload={},
        ),
    )
    await bus.clear()
    assert await bus.get_messages("bob") == []
