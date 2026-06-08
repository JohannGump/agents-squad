from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ValidationError

from core.models.base import BaseLLMClient, GenerationConfig, ModelConfig


class LiteLLMClient(BaseLLMClient):
    def __init__(
        self,
        name: str,
        config: ModelConfig,
    ) -> None:
        super().__init__(name=name, config=config)

    async def generate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> str:
        import litellm

        cfg = config or GenerationConfig()
        params: dict[str, Any] = {
            "model": self.config.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": cfg.temperature,
        }
        if cfg.max_tokens is not None:
            params["max_tokens"] = cfg.max_tokens
        if cfg.top_p is not None:
            params["top_p"] = cfg.top_p
        if cfg.timeout is not None:
            params["timeout"] = cfg.timeout

        params.update(cfg.extra_params)
        params.update(kwargs)

        try:
            response = await litellm.acompletion(**params)
        except Exception as exc:
            raise RuntimeError(f"LLM generation failed: {exc}") from exc

        return response.choices[0].message.content

    async def generate_json(
        self,
        prompt: str,
        schema: type[BaseModel],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> BaseModel:
        import litellm

        cfg = config or GenerationConfig()
        schema_description = json.dumps(schema.model_json_schema(), indent=2)
        system_prompt = (
            "You must respond with valid JSON only, no markdown, no code fences.\n"
            f"Output schema:\n{schema_description}"
        )

        params: dict[str, Any] = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "temperature": cfg.temperature,
            "response_format": {"type": "json_object"},
        }
        if cfg.max_tokens is not None:
            params["max_tokens"] = cfg.max_tokens
        if cfg.top_p is not None:
            params["top_p"] = cfg.top_p
        if cfg.timeout is not None:
            params["timeout"] = cfg.timeout

        params.update(cfg.extra_params)
        params.update(kwargs)

        try:
            response = await litellm.acompletion(**params)
        except Exception as exc:
            raise RuntimeError(f"LLM JSON generation failed: {exc}") from exc

        raw = response.choices[0].message.content
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Failed to parse LLM response as JSON: {exc}") from exc

        try:
            return schema.model_validate(data)
        except ValidationError as exc:
            raise RuntimeError(f"LLM response validation failed: {exc}") from exc
