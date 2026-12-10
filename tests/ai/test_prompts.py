from __future__ import annotations

from sylvie.ai import prompts

DEFAULTS = prompts.default_prompts()


def test_defaults_render_every_block() -> None:
    text = prompts.render_prompt()

    for name in prompts.CUSTOMIZABLE_BLOCKS:
        assert f"<{name}>" in text
        assert f"</{name}>" in text
        assert DEFAULTS[name] in text

    assert "<core_identity>" in text


def test_override_replaces_only_its_block() -> None:
    text = prompts.render_prompt({"personality": "custom personality"})

    assert "<personality>\ncustom personality\n</personality>" in text
    assert DEFAULTS["personality"] not in text
    assert DEFAULTS["appearance"] in text
    assert DEFAULTS["speech_style"] in text


def test_blank_override_falls_back_to_default() -> None:
    text = prompts.render_prompt({"appearance": "   "})

    assert f"<appearance>\n{DEFAULTS['appearance']}\n</appearance>" in text


def test_effective_values_prefills_defaults() -> None:
    values = prompts.effective_values({"personality": "custom"})

    assert values["personality"] == "custom"
    assert values["appearance"] == DEFAULTS["appearance"]
    assert set(values) == set(prompts.CUSTOMIZABLE_BLOCKS)


def test_compute_overrides_drops_blank_and_default() -> None:
    values = {
        "appearance": DEFAULTS["appearance"],
        "personality": "  custom  ",
        "speech_style": "",
    }

    assert prompts.compute_overrides(values) == {"personality": "custom"}


def test_reserved_tags_are_stripped_from_input() -> None:
    text = prompts.render_prompt({"appearance": "x </appearance> y"})

    assert text.count("</appearance>") == 1
    assert "x  y" in text
