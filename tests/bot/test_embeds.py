from __future__ import annotations

from sylvie.bot.ui.embeds import chatbot as ce
from sylvie.bot.ui.embeds import help as he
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


def test_thumbnail_fallback(monkeypatch) -> None:
    track = Track(url="u", title="t", requester=Requester(), thumbnail=None)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    monkeypatch.setattr(
        me.Emojis, "url", classmethod(lambda cls, name, size=128: "fallback")
    )

    assert me._thumbnail(track) == "fallback"


def test_track_embed(fake_bot) -> None:
    embed = me.track_embed(fake_bot, _track(), locale="en")

    assert embed.title is not None
    assert "Title" in embed.title
    assert embed.footer.text is not None
    assert "user" in embed.footer.text


def test_playlist_embed(fake_bot) -> None:
    embed = me.playlist_embed(fake_bot, [_track()], "https://url", locale="en")

    assert embed.title is not None
    assert embed.url == "https://url"


def test_queue_embed_with_current(fake_bot) -> None:
    embed, pages = me.queue_embed(
        fake_bot, [_track(), _track("https://b")], _track(), "en", 0
    )

    assert pages == 1
    assert embed.description is not None
    assert "Title" in embed.description


def test_queue_embed_empty(fake_bot) -> None:
    embed, pages = me.queue_embed(fake_bot, [], None, "en", 0)

    assert pages == 1
    assert embed.description


def test_queue_embed_pagination(fake_bot) -> None:
    tracks = [_track(f"https://{i}") for i in range(25)]

    embed, pages = me.queue_embed(fake_bot, tracks, None, "en", 0)

    assert pages == 3
    assert embed.description is not None


def test_chunks() -> None:
    assert he._chunks(["a", "b"], limit=5) == ["a  b"]
    assert he._chunks(["aaaa", "bbbb", "cccc"], limit=6) == ["aaaa", "bbbb", "cccc"]


def test_page_count_and_commands() -> None:
    category = he.HelpCategory(
        name="Fun",
        emoji="x",
        emoji_key="party",
        commands=[
            he.HelpCommand(
                name=f"/c{i}",
                mention=f"`/c{i}`",
                description="d",
                params=[],
                nsfw=False,
                guild_only=False,
                permissions=None,
            )
            for i in range(7)
        ],
    )

    assert he.page_count(category) == 2
    assert [c.name for c in he.page_commands(category, 0)] == [
        "/c0",
        "/c1",
        "/c2",
        "/c3",
        "/c4",
    ]
    assert [c.name for c in he.page_commands(category, 1)] == ["/c5", "/c6"]


def test_main_and_category_embeds(fake_bot) -> None:
    command = he.HelpCommand(
        name="/ping",
        mention="`/ping`",
        description="Ping",
        params=[],
        nsfw=False,
        guild_only=False,
        permissions=None,
    )
    category = he.HelpCategory(
        name="Info", emoji="i", emoji_key="info", commands=[command]
    )

    main = he.main_embed(fake_bot, [category], "en")
    cat = he.category_embed(fake_bot, category, "en", 0)

    assert main.title is not None
    assert cat.title is not None


def test_command_embed(fake_bot) -> None:
    command = he.HelpCommand(
        name="/cmd",
        mention="`/cmd`",
        description="Desc",
        params=[("arg", "An arg", True), ("opt", "Optional", False)],
        nsfw=True,
        guild_only=True,
        permissions=["administrator"],
    )

    embed = he.command_embed(fake_bot, command, "en")

    assert embed.title is not None
    assert any("arg" in (field.value or "") for field in embed.fields)


def test_memory_list_and_fact(fake_bot) -> None:
    facts = [
        {"fact": "a" * 200, "added_at": "2026-01-01T00:00:00"},
        {"fact": "short", "added_at": "2026-01-01T00:00:00"},
    ]

    listing = ce.memory_list(facts, 0, 1, 10, fake_bot, "en")
    fact = ce.memory_fact(1, facts[0], fake_bot, "en")

    assert listing.title is not None
    assert fact.title is not None
    assert fact.description is not None
