"""LLM configuration, read from environment (OpenAI-compatible endpoint)."""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class LLMConfig:
    base_url: str
    api_key: str
    model: str
    prompt_version: str = "v1"

    @classmethod
    def from_env(cls) -> "LLMConfig":
        base_url = os.environ.get("CLAIMGEN_LLM_BASE_URL") or os.environ.get(
            "OPENAI_BASE_URL"
        )
        api_key = os.environ.get("CLAIMGEN_LLM_API_KEY") or os.environ.get(
            "OPENAI_API_KEY"
        )
        model = os.environ.get("CLAIMGEN_LLM_MODEL", "gpt-4o-mini")
        if not base_url:
            raise ConfigError(
                "CLAIMGEN_LLM_BASE_URL (or OPENAI_BASE_URL) is required."
            )
        if not api_key:
            raise ConfigError(
                "CLAIMGEN_LLM_API_KEY (or OPENAI_API_KEY) is required."
            )
        return cls(base_url=base_url, api_key=api_key, model=model)
