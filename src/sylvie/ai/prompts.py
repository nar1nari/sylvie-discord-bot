from __future__ import annotations

import re
from collections.abc import Mapping
from functools import lru_cache
from importlib.resources import files

CUSTOMIZABLE_BLOCKS: tuple[str, ...] = (
    "appearance",
    "personality",
    "likes_and_dislikes",
    "speech_style",
    "example_messages",
)

_BLOCK_NAMES = "|".join(map(re.escape, CUSTOMIZABLE_BLOCKS))

_RESERVED_TAG_RE = re.compile(
    rf"</?(?:{_BLOCK_NAMES})\b[^>]*>",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def _template() -> str:
    return files("sylvie").joinpath("prompts", "sylvie.md").read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def default_prompts() -> dict[str, str]:
    base = files("sylvie").joinpath("prompts", "defaults")
    return {
        name: base.joinpath(f"{name}.md").read_text(encoding="utf-8").strip()
        for name in CUSTOMIZABLE_BLOCKS
    }


def _sanitize(text: str) -> str:
    return _RESERVED_TAG_RE.sub("", text).strip()


def effective_values(overrides: Mapping[str, str] | None) -> dict[str, str]:
    defaults = default_prompts()
    overrides = overrides or {}
    return {
        name: _sanitize(overrides.get(name) or "") or defaults[name]
        for name in CUSTOMIZABLE_BLOCKS
    }


def render_prompt(overrides: Mapping[str, str] | None = None) -> str:
    template = _template()
    values = effective_values(overrides)

    for name in CUSTOMIZABLE_BLOCKS:
        content = values[name]
        pattern = re.compile(rf"<{re.escape(name)}>.*?</{re.escape(name)}>", re.DOTALL)
        template = pattern.sub(
            lambda _match, tag=name, body=content: f"<{tag}>\n{body}\n</{tag}>",
            template,
            count=1,
        )

    return template


def compute_overrides(
    values: Mapping[str, str], defaults: Mapping[str, str] | None = None
) -> dict[str, str]:
    defaults = defaults or default_prompts()
    overrides: dict[str, str] = {}
    for name in CUSTOMIZABLE_BLOCKS:
        value = _sanitize(values.get(name) or "")
        if value and value != defaults[name]:
            overrides[name] = value
    return overrides
