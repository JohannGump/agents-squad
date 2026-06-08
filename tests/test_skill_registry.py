from __future__ import annotations

import pytest

from core.skills.base import BaseSkill, SkillResult
from core.skills.registry import SkillRegistry


class _DummySkill(BaseSkill):
    async def run(
        self,
        input: dict[str, object],
        context: dict[str, object] | None = None,
    ) -> SkillResult:
        return SkillResult(status="success", output=input)


@pytest.fixture
def registry() -> SkillRegistry:
    r = SkillRegistry()
    r.register(_DummySkill(name="skill_a", description="Skill A"))
    r.register(_DummySkill(name="skill_b", description="Skill B"))
    return r


def test_register_duplicate_raises(registry: SkillRegistry) -> None:
    with pytest.raises(ValueError, match="already registered"):
        registry.register(_DummySkill(name="skill_a", description="dup"))


def test_get_existing(registry: SkillRegistry) -> None:
    skill = registry.get("skill_a")
    assert skill.name == "skill_a"


def test_get_unknown_raises(registry: SkillRegistry) -> None:
    with pytest.raises(KeyError, match="unknown_skill"):
        registry.get("unknown_skill")


def test_exists(registry: SkillRegistry) -> None:
    assert registry.exists("skill_a") is True
    assert registry.exists("unknown") is False


def test_list_skills(registry: SkillRegistry) -> None:
    skills = registry.list_skills()
    names = {s["name"] for s in skills}
    assert names == {"skill_a", "skill_b"}


@pytest.mark.asyncio
async def test_run_skill(registry: SkillRegistry) -> None:
    result = await registry.run_skill("skill_a", {"y": 2})
    assert result.status == "success"
    assert result.output == {"y": 2}


@pytest.mark.asyncio
async def test_run_skill_with_context(registry: SkillRegistry) -> None:
    result = await registry.run_skill("skill_a", {"y": 2}, context={"env": "test"})
    assert result.status == "success"


@pytest.mark.asyncio
async def test_run_unknown_skill_raises(registry: SkillRegistry) -> None:
    with pytest.raises(KeyError):
        await registry.run_skill("does_not_exist", {})
