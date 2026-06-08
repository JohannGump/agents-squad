from __future__ import annotations

import abc
from typing import Any

from pydantic import BaseModel, Field


class ModelConfig(BaseModel):
    model: str
    provider: str | None = None
    api_base: str | None = None
    api_key_env_var: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class GenerationConfig(BaseModel):
    temperature: float = 0.2
    max_tokens: int | None = None
    top_p: float | None = None
    timeout: float | None = None
    extra_params: dict[str, Any] = Field(default_factory=dict)


class BaseLLMClient(abc.ABC):
    def __init__(self, name: str, config: ModelConfig) -> None:
        self.name = name
        self.config = config

    @abc.abstractmethod
    async def generate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> str:
        ...

    @abc.abstractmethod
    async def generate_json(
        self,
        prompt: str,
        schema: type[BaseModel],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> BaseModel:
        ...
