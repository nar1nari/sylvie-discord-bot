from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Provider:
    key: str
    label: str
    prefix: str
    default_model: str


PROVIDERS = {
    p.key: p
    for p in [
        Provider("openai", "OpenAI", "openai", "gpt-4o-mini"),
        Provider("anthropic", "Anthropic", "anthropic", "claude-sonnet-4-5"),
        Provider("gemini", "Google Gemini", "gemini", "gemini-2.5-flash"),
        Provider("deepseek", "DeepSeek", "deepseek", "deepseek-chat"),
        Provider("groq", "Groq", "groq", "llama-3.3-70b-versatile"),
        Provider("openrouter", "OpenRouter", "openrouter", "openai/gpt-4o-mini"),
    ]
}


@dataclass(frozen=True)
class AIConfig:
    provider: str
    model: str
    api_key: str

    @property
    def litellm_model(self) -> str:
        return f"{PROVIDERS[self.provider].prefix}/{self.model}"
