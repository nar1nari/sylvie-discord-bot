from __future__ import annotations

import pytest

from sylvie.ai.providers import PROVIDERS, AIConfig


def test_providers_registered() -> None:
    assert set(PROVIDERS) == {
        "openai",
        "anthropic",
        "gemini",
        "deepseek",
        "groq",
        "openrouter",
    }
    assert PROVIDERS["openai"].default_model == "gpt-4o-mini"


@pytest.mark.parametrize(
    ("provider", "expected"),
    [
        ("openai", "openai/gpt-4o-mini"),
        ("anthropic", "anthropic/claude-sonnet-4-5"),
        ("gemini", "gemini/gemini-2.5-flash"),
        ("deepseek", "deepseek/deepseek-chat"),
        ("groq", "groq/llama-3.3-70b-versatile"),
        ("openrouter", "openrouter/openai/gpt-4o-mini"),
    ],
)
def test_litellm_model(provider: str, expected: str) -> None:
    config = AIConfig(provider, PROVIDERS[provider].default_model, "key")

    assert config.litellm_model == expected


def test_unknown_provider_raises() -> None:
    with pytest.raises(KeyError):
        _ = AIConfig("unknown", "model", "key").litellm_model
