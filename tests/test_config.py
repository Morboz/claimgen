"""LLMConfig-from-env tests."""

import pytest

from claimgen.config import ConfigError, LLMConfig


def _clean_env(monkeypatch):
    for key in (
        "CLAIMGEN_LLM_BASE_URL",
        "OPENAI_BASE_URL",
        "CLAIMGEN_LLM_API_KEY",
        "OPENAI_API_KEY",
        "CLAIMGEN_LLM_MODEL",
    ):
        monkeypatch.delenv(key, raising=False)


def test_from_env_reads_claimgen_prefixed_vars(monkeypatch):
    _clean_env(monkeypatch)
    monkeypatch.setenv("CLAIMGEN_LLM_BASE_URL", "https://x")
    monkeypatch.setenv("CLAIMGEN_LLM_API_KEY", "k")
    cfg = LLMConfig.from_env()
    assert cfg.base_url == "https://x"
    assert cfg.api_key == "k"
    assert cfg.model == "gpt-4o-mini"


def test_from_env_falls_back_to_openai_vars(monkeypatch):
    _clean_env(monkeypatch)
    monkeypatch.setenv("OPENAI_BASE_URL", "https://oai")
    monkeypatch.setenv("OPENAI_API_KEY", "ok")
    monkeypatch.setenv("CLAIMGEN_LLM_MODEL", "custom-model")
    cfg = LLMConfig.from_env()
    assert cfg.base_url == "https://oai"
    assert cfg.model == "custom-model"


def test_from_env_raises_when_base_url_missing(monkeypatch):
    _clean_env(monkeypatch)
    monkeypatch.setenv("CLAIMGEN_LLM_API_KEY", "k")
    with pytest.raises(ConfigError):
        LLMConfig.from_env()
