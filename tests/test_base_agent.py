from __future__ import annotations

import pytest

from core.agents.base import BaseAgent
from core.agents.schemas import AgentContext, AgentResult, AgentTask


class _FailingAgent(BaseAgent):
    async def execute(self, task: AgentTask, context: AgentContext) -> AgentResult:
        msg = f"simulated failure for {task.task_id}"
        raise RuntimeError(msg)


class _AsyncBool:
    def __init__(self, value: bool = True) -> None:
        self._value = value

    async def __call__(self, **kwargs: object) -> object:
        return self._value


@pytest.fixture
def failing_agent() -> _FailingAgent:
    return _FailingAgent(
        name="failer",
        description="always fails",
        llm_client=_AsyncBool(),  # type: ignore[arg-type]
        memory_provider=_AsyncBool(),  # type: ignore[arg-type]
    )


@pytest.mark.asyncio
async def test_run_returns_failed_on_execute_error(
    failing_agent: _FailingAgent,
) -> None:
    task = AgentTask(task_id="t1", objective="test", input_data={})
    context = AgentContext()
    result = await failing_agent.run(task, context)

    assert result.status == "failed"
    assert result.task_id == "t1"
    assert result.error is not None
    assert "simulated failure" in result.error


@pytest.mark.asyncio
async def test_run_includes_agent_name(failing_agent: _FailingAgent) -> None:
    task = AgentTask(task_id="t2", objective="test", input_data={})
    context = AgentContext()
    result = await failing_agent.run(task, context)

    assert result.agent_name == "failer"


@pytest.mark.asyncio
async def test_validate_task_rejects_empty_task_id() -> None:
    agent = _FailingAgent(
        name="validator",
        description="test",
        llm_client=_AsyncBool(),  # type: ignore[arg-type]
        memory_provider=_AsyncBool(),  # type: ignore[arg-type]
    )
    task = AgentTask(task_id="", objective="", input_data={})

    with pytest.raises(ValueError, match="task_id and objective are required"):
        agent.validate_task(task)
