from __future__ import annotations

import discord
import pytest

from sylvie.bot.ui.emojis import EmojiRegistry, Emojis


class LoadedEmoji:
    name = "party"
    id = 1
    animated = False
    url = "https://cdn/party"

    def __str__(self) -> str:
        return "<:party:1>"


@pytest.fixture
def loaded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(EmojiRegistry, "_loaded", {"party": LoadedEmoji()})


def test_descriptor_fallback() -> None:
    assert isinstance(Emojis.PARTY, str)
    assert Emojis.PARTY == "🎉"


def test_descriptor_loaded(loaded: None) -> None:
    assert Emojis.PARTY == "<:party:1>"


def test_get_loaded_and_fallback(loaded: None) -> None:
    assert Emojis.get("PARTY") == "<:party:1>"
    assert Emojis.get("missing", "fallback") == "fallback"


def test_url(loaded: None) -> None:
    assert Emojis.url("party", size=64) == "https://cdn/party?size=64"
    assert Emojis.url("missing") is None


def test_partial(loaded: None) -> None:
    partial = Emojis.partial("party")

    assert isinstance(partial, discord.PartialEmoji)
    assert partial.name == "party"
    assert partial.id == 1
    assert Emojis.partial("missing") is None
