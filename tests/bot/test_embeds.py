from __future__ import annotations

import discord
import pytest

from sylvie.bot.ui import embeds
from sylvie.bot.ui.embeds import music as me
from sylvie.services.music import Track


class Requester:
    display_name = "user"
    display_avatar = "https://avatar"


def _track(url: str = "https://youtu.be/x") -> Track:
    return Track(
        url=url,
        title="Title",
        requester=Requester(),  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        duration=65,
        author="Author",
        thumbnail="https://thumb",
    )


def test_format_duration() -> None:
    assert me._format_duration(0) == "0:00"
    assert me._format_duration(65) == "1:05"
    assert me._format_duration(3661) == "1:01:01"


def test_escape_helpers() -> None:
    assert me._escape_link_label("a[b]\\c") == "a\\[b\\]\\\\c"
    assert me._escape_link_url("a b(c)") == "a%20b%28c%29"


def test_track_link() -> None:
    link = me._track_link(_track())

    assert link.startswith("[**Title**]")
    assert "https://youtu.be/x" in link


def test_thumbnail_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    track = Track(url="u", title="t", requester=Requester(), thumbnail=None)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    monkeypatch.setattr(
        me.Emojis, "url", classmethod(lambda cls, name, size=128: "fallback")
    )

    assert me._thumbnail(track) == "fallback"


def test_track_embed(fake_bot) -> None:
    embed = me.track_embed(fake_bot, _track(), locale="en")

    assert embed.title is not None
    assert "Title" in embed.title
    assert embed.url == "https://youtu.be/x"
    assert embed.description is not None
    assert embed.thumbnail.url == "https://thumb"
    assert embed.footer.text is not None
    assert "user" in embed.footer.text
    assert embed.footer.icon_url == "https://avatar"
    fields = {field.name or "": field.value or "" for field in embed.fields}
    assert any("Author" in name for name in fields)
    assert any("1:05" in value for value in fields.values())


def test_track_embed_without_author_or_duration(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        me.Emojis,
        "url",
        classmethod(lambda cls, name, size=128: "https://fallback"),
    )
    track = Track(
        url="https://youtu.be/x",
        title="Title",
        requester=Requester(),  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        duration=None,
        author=None,
        thumbnail=None,
    )

    embed = me.track_embed(fake_bot, track, locale="en")

    assert embed.fields == []
    assert embed.thumbnail.url == "https://fallback"


def test_playlist_embed(fake_bot) -> None:
    embed = me.playlist_embed(fake_bot, [_track()], "https://url", locale="en")

    assert embed.title is not None
    assert "Playlist" in embed.title
    assert embed.url == "https://url"
    assert embed.thumbnail.url == "https://thumb"
    assert embed.footer.text is not None
    assert "user" in embed.footer.text


def test_semantic_embeds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        embeds.Emojis,
        "url",
        classmethod(lambda cls, name, size=128: f"https://emoji/{name}"),
    )

    success = embeds.success("Done", "Description")
    assert success.color == discord.Colour.brand_green()
    assert success.title == f"{embeds.Emojis.SUCCESS}  Done"
    assert success.thumbnail.url == "https://emoji/sylv_like"

    error = embeds.error("Oops", "Bad")
    assert error.color == discord.Colour.brand_red()
    assert error.thumbnail.url == "https://emoji/sylv_thinking"

    warning = embeds.warning("Careful", "Hmm")
    assert warning.color == discord.Colour.yellow()
    assert warning.thumbnail.url == "https://emoji/sylv_hushed"

    info = embeds.info("Info", "Text", url="https://example.com")
    assert info.color == discord.Colour.blue()
    assert info.url == "https://example.com"
    assert info.thumbnail.url is None
