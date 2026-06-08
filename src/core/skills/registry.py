from __future__ import annotations

from typing import Any

from core.skills.base import BaseSkill, SkillResult


class SkillRegistry:
    def __init__(self) -> None:
        self._skills: dict[str, BaseSkill] = {}

    def register(self, skill: BaseSkill) -> None:
        if skill.name in self._skills:
            raise ValueError(f"Skill '{skill.name}' is already registered")
        self._skills[skill.name] = skill

    def get(self, name: str) -> BaseSkill:
        if name not in self._skills:
            raise KeyError(f"Skill '{name}' not found")
        return self._skills[name]

    def exists(self, name: str) -> bool:
        return name in self._skills

    def list_skills(self) -> list[dict[str, str]]:
        return [
            {"name": skill.name, "description": skill.description}
            for skill in self._skills.values()
        ]

    async def run_skill(
        self,
        name: str,
        input: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> SkillResult:
        skill = self.get(name)
        return await skill.run(input, context=context)
