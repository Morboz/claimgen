"""OpenAI-compatible LLM client producing structured claims.

Uses JSON mode (``response_format={"type": "json_object"}``) for portability
across OpenAI-compatible endpoints (OpenAI, ZhipuAI/GLM compat, OpenRouter,
local vLLM), then validates the payload with pydantic. Structured-outputs
(``json_schema``) is a future optimization once all target endpoints support it.
"""

from __future__ import annotations

import json
import warnings

from openai import OpenAI
from pydantic import ValidationError

from .config import LLMConfig
from .prompt import (
    FILE_SYSTEM_PROMPT,
    SYSTEM_PROMPT,
    build_user_prompt,
    build_user_prompt_for_file,
)
from .schema import Claim


class LLMError(RuntimeError):
    pass


class ClaimGenerator:
    """Calls an OpenAI-compatible chat endpoint and parses claims."""

    def __init__(self, config: LLMConfig) -> None:
        self._config = config
        self._client = OpenAI(base_url=config.base_url, api_key=config.api_key)

    def generate(self, qualified_name: str, explore_context: str) -> list[Claim]:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(qualified_name, explore_context)},
        ]
        raw = self._call(messages)
        return _parse_claims(raw)

    def generate_for_file(
        self, file_path: str, line_numbered_source: str
    ) -> list[Claim]:
        """File-axis peer to :meth:`generate` (#9). Uses FILE_SYSTEM_PROMPT."""
        messages = [
            {"role": "system", "content": FILE_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": build_user_prompt_for_file(file_path, line_numbered_source),
            },
        ]
        raw = self._call(messages)
        return _parse_claims(raw)

    def _call(self, messages: list[dict]) -> str:
        try:
            resp = self._client.chat.completions.create(
                model=self._config.model,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0,
            )
        except Exception as exc:  # noqa: BLE001 - surface as a domain error
            raise LLMError(f"LLM request failed: {exc}") from exc
        return resp.choices[0].message.content or ""


def _parse_claims(raw_json: str) -> list[Claim]:
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise LLMError(f"LLM did not return valid JSON: {exc}") from exc
    raw_claims = data.get("claims") if isinstance(data, dict) else None
    if not isinstance(raw_claims, list):
        raise LLMError("LLM JSON missing 'claims' list.")
    claims: list[Claim] = []
    for item in raw_claims:
        try:
            claims.append(Claim.model_validate(item))
        except ValidationError as exc:
            # Per-claim resilience: a single malformed claim (e.g. the LLM
            # omitting claim_text) must not discard the target's other claims.
            warnings.warn(f"skipped malformed LLM claim: {exc}", stacklevel=2)
    return claims
