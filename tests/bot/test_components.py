from __future__ import annotations

from types import SimpleNamespace

import discord
import pytest

from sylvie.bot.ui import components
from sylvie.bot.ui.components import birthday as bd
from sylvie.bot.ui.components import chatbot as ce
from sylvie.bot.ui.components import help as he
from sylvie.bot.ui.components import media as mde
from sylvie.bot.ui.components import music as me
from sylvie.bot.ui.components import settings as se
from sylvie.bot.ui.components.pages import (
    MAX_DESCRIPTION_LENGTH,
    Pages,
    chunk_parts,
    paginate_lines,
)
from sylvie.bot.ui.components.semantic import error, info, success, warning
from sylvie.bot.ui.emojis import Emojis
from sylvie.services.music import Track
from tests.bot.component_helpers import media_urls, text, texts, thumbnails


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


def test_card_helpers() -> None:
    card = components.Card(accent=discord.Colour.blue())
    card.header("X", "Title", thumbnail="https://thumb")
    card.divider()
    card.text("Body")
    card.footer("Foot")
    card.media("https://image", description="img")
    card.actions(discord.ui.Button(label="Link", url="https://example.com"))

    assert any("## X Title" in value for value in texts(card))
    assert any(value == "Body" for value in texts(card))
    assert any(value == "-# Foot" for value in texts(card))
    assert media_urls(card) == ["https://image"]
    assert any(isinstance(item, discord.ui.Separator) for item in card.walk_children())
    assert any(isinstance(item, discord.ui.ActionRow) for item in card.walk_children())


def test_card_header_without_emoji() -> None:
    card = components.Card(spoiler=True)
    card.header(None, "Title")

    assert "## Title" in text(card)


def test_semantic_builders(fake_bot, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        components.semantic.Emojis,
        "url",
        classmethod(lambda cls, name, size=128: f"https://emoji/{name}"),
    )

    card = success("Done", "Description", footer="F", extra=["Extra"])
    assert card.accent_color == discord.Colour.brand_green()
    assert thumbnails(card)[0].media.url == "https://emoji/sylv_like"
    content = text(card)
    assert "Description" in content
    assert "Extra" in content
    assert "F" in content
    section = card.children[0]
    assert isinstance(section, discord.ui.Section)
    assert len(section.children) == 2
    assert isinstance(section.children[0], discord.ui.TextDisplay)
    assert isinstance(section.children[1], discord.ui.TextDisplay)
    assert "Done" in section.children[0].content
    assert "Description" in section.children[1].content

    err = error("Oops", "Bad")
    assert err.accent_color == discord.Colour.brand_red()
    assert thumbnails(err)[0].media.url == "https://emoji/sylv_thinking"

    warn = warning("Careful", "Hmm")
    assert warn.accent_color == discord.Colour.yellow()
    assert thumbnails(warn)[0].media.url == "https://emoji/sylv_hushed"

    plain = info("Info", "Text")
    assert plain.accent_color == discord.Colour.blue()
    assert thumbnails(plain) == []


def test_semantic_description_without_title() -> None:
    card = success(description="Only description")
    assert "Only description" in text(card)


def test_media_card() -> None:
    card = mde.media_card(
        "https://image",
        title="Post",
        emoji="X",
        description="Desc",
        footer="Tags",
        link_label="Source",
        link_url="https://source",
    )

    content = text(card)
    assert "Post" in content
    assert "Desc" in content
    assert "Tags" in content
    assert media_urls(card) == ["https://image"]
    buttons = [
        item for item in card.walk_children() if isinstance(item, discord.ui.Button)
    ]
    assert buttons[0].url == "https://source"


def test_pages_lazy_and_bounds() -> None:
    calls: list[int] = []
    pages = Pages(
        2, lambda index: (calls.append(index), info(description=str(index)))[1]
    )

    assert len(pages) == 2
    assert calls == []
    assert "1" in text(pages.render(1))
    assert calls == [1]

    with pytest.raises(IndexError):
        pages.render(2)

    with pytest.raises(ValueError):
        Pages(0, lambda _: info(description="x"))


def test_pages_from_cards_and_chunks() -> None:
    cards = [info(description="a"), info(description="b")]
    pages = Pages.from_cards(cards)
    assert len(pages) == 2
    assert text(pages.render(0)) == "a"

    chunks = Pages.from_chunks(["x", "y"], lambda value: info(description=value))
    assert text(chunks.render(1)) == "y"

    with pytest.raises(ValueError):
        Pages.from_cards([])
    with pytest.raises(ValueError):
        Pages.from_chunks([], lambda value: info(description=value))


def test_paginate_lines_and_truncate() -> None:
    assert paginate_lines(["a", "b"]) == ["a\nb"]

    long_line = "x" * (MAX_DESCRIPTION_LENGTH + 10)
    pages = paginate_lines([long_line])
    assert len(pages) == 1
    assert len(pages[0]) == MAX_DESCRIPTION_LENGTH
    assert pages[0].endswith("…")

    line = "x" * (MAX_DESCRIPTION_LENGTH - 5)
    assert len(paginate_lines([line, line])) == 2


def test_chunk_parts() -> None:
    assert chunk_parts(["a", "b"], limit=5) == ["a  b"]
    assert chunk_parts(["aaaa", "bbbb", "cccc"], limit=6) == [
        "aaaa",
        "bbbb",
        "cccc",
    ]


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


def test_queue_pages_with_current(fake_bot) -> None:
    pages = me.queue_pages(fake_bot, [_track(), _track("https://b")], _track(), "en")

    assert len(pages) == 1
    card = pages.render(0)
    items = list(card.children)
    assert isinstance(items[0], discord.ui.Section)
    section_texts = [
        child.content
        for child in items[0].children
        if isinstance(child, discord.ui.TextDisplay)
    ]
    assert section_texts[0].startswith("## ")
    assert "Now playing" in section_texts[0]
    assert "Title" in section_texts[1]
    assert "https://youtu.be/x" in section_texts[1]
    assert isinstance(items[0].accessory, discord.ui.Thumbnail)
    assert items[0].accessory.media.url == "https://thumb"
    assert isinstance(items[1], discord.ui.Separator)
    assert isinstance(items[2], discord.ui.TextDisplay)
    assert items[2].content.startswith("## ")
    assert "Upcoming" in items[2].content
    assert isinstance(items[3], discord.ui.TextDisplay)
    assert "https://b" in items[3].content

    content = text(card)
    assert "Title" in content
    assert "https://b" in content


def test_queue_pages_empty(fake_bot) -> None:
    pages = me.queue_pages(fake_bot, [], None, "en")

    assert len(pages) == 1
    assert text(pages.render(0))


def test_queue_pages_pagination(fake_bot) -> None:
    tracks = [_track(f"https://{i}") for i in range(25)]

    pages = me.queue_pages(fake_bot, tracks, None, "en")

    assert len(pages) == 3
    assert "https://24" in text(pages.render(2))


def test_help_page_count_and_commands() -> None:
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


def test_help_cards(fake_bot) -> None:
    command = he.HelpCommand(
        name="/cmd",
        mention="`/cmd`",
        description="Desc",
        params=[("arg", "An arg", True), ("opt", "Optional", False)],
        nsfw=True,
        guild_only=True,
        permissions=["administrator"],
    )
    category = he.HelpCategory(
        name="Info", emoji="i", emoji_key="info", commands=[command]
    )

    main = he.main_card(fake_bot, [category], "en")
    cat = he.category_card(fake_bot, category, "en", 0)
    cmd = he.command_card(fake_bot, command, "en")

    assert "Info" in text(main)
    assert "Info" in text(cat)
    cmd_text = text(cmd)
    assert "`/cmd`" in cmd_text
    assert "arg" in cmd_text
    assert "opt" in cmd_text
    assert "Administrator" in cmd_text
    assert "NSFW" in cmd_text


def test_help_command_permissions_empty_means_admin(fake_bot) -> None:
    command = he.HelpCommand(
        name="/admin",
        mention="`/admin`",
        description="Desc",
        params=[],
        nsfw=False,
        guild_only=False,
        permissions=[],
    )

    assert "Administrator" in text(he.command_card(fake_bot, command, "en"))


def test_memory_cards(fake_bot) -> None:
    facts = [
        {"fact": "a" * 200, "added_at": "2026-01-01T00:00:00"},
        {"fact": "short", "added_at": "2026-01-01T00:00:00"},
    ]

    page = ce.memory_list_card(facts, 0, 1, 10, fake_bot, "en")
    pages = ce.memory_pages(facts, 10, fake_bot, "en")
    fact = ce.memory_fact_card(1, facts[0], fake_bot, "en")
    empty = ce.memory_empty_card(fake_bot, "en")

    content = text(page)
    assert "1." in content
    assert "…" in content
    assert "2." in content
    assert len(pages) == 1
    assert "a" * 200 in text(fact)
    assert "1" in text(empty) or text(empty)


def test_memory_empty_page(fake_bot) -> None:
    pages = ce.memory_pages([], 10, fake_bot, "en")
    assert len(pages) == 1
    assert text(pages.render(0))


def test_forget_card(fake_bot) -> None:
    card = ce.forget_card(fake_bot, 2, [5, 99], "en")
    content = text(card)
    separators = sum(
        isinstance(item, discord.ui.Separator) for item in card.walk_children()
    )

    assert "Forgotten" in content
    assert "**2**" in content
    assert "`5, 99`" in content
    assert separators >= 1

    clean = ce.forget_card(fake_bot, 1, [], "en")
    clean_separators = sum(
        isinstance(item, discord.ui.Separator) for item in clean.walk_children()
    )
    assert "Never had these" not in text(clean)
    assert clean_separators < separators


def test_settings_cards(fake_bot) -> None:
    model = se.ai_model_saved_card(fake_bot, "OpenAI", "gpt-4o-mini", "en")
    model_text = text(model)
    assert "AI model saved" in model_text
    assert f"{Emojis.SETTINGS} **Provider:** OpenAI" in model_text
    assert f"{Emojis.CHATBOT} **Model:** `gpt-4o-mini`" in model_text
    assert f"{Emojis.INFO} **API key:** saved" in model_text

    birthday = se.birthday_saved_card(fake_bot, True, 42, "en")
    birthday_text = text(birthday)
    assert "Birthday notifications saved" in birthday_text
    assert f"{Emojis.CAKE} **Notifications:** Yes" in birthday_text
    assert f"{Emojis.RADIO_WAVES} **Channel:** <#42>" in birthday_text

    birthday_off = se.birthday_saved_card(fake_bot, False, None, "en")
    off_text = text(birthday_off)
    assert "**Notifications:** No" in off_text
    assert "**Channel:** Not selected" in off_text

    reset = se.ai_reset_card(fake_bot, "en")
    reset_text = text(reset)
    assert "AI settings reset" in reset_text
    assert (
        f"{Emojis.BROOM} Provider, model and API key have been removed "
        "from the database." in reset_text
    )

    customize = se.ai_customize_saved_card(
        fake_bot,
        ["appearance", "speech_style"],
        len(
            (
                "appearance",
                "personality",
                "likes_and_dislikes",
                "speech_style",
                "example_messages",
            )
        ),
        "en",
    )
    customize_text = text(customize)
    assert "Prompt saved" in customize_text
    assert (
        f"{Emojis.NOTE} Sylvie's prompt customization has been saved." in customize_text
    )
    assert f"{Emojis.SLIDER} **Customized blocks:** 2/5" in customize_text
    assert "Appearance, Speech style" in customize_text

    default_customize = se.ai_customize_saved_card(fake_bot, [], 5, "en")
    default_text = text(default_customize)
    assert "**Customized blocks:** 0/5" in default_text
    assert "All blocks use defaults." in default_text


def test_birthday_cards(fake_bot, monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import date

    monkeypatch.setattr(bd, "_today", lambda: date(2026, 1, 1))
    user = SimpleNamespace(
        display_name="User",
        mention="@user",
        display_avatar=SimpleNamespace(url="https://avatar"),
    )

    set_card = bd.set_card(fake_bot, 1, 2, "en")
    set_text = text(set_card)
    assert "Birthday saved" in set_text
    assert "01.02" in set_text
    assert "<t:" in set_text

    get_card = bd.get_card(fake_bot, user, 1, 1, 2000, "en")  # ty: ignore[invalid-argument-type]
    get_text = text(get_card)
    assert "User" in get_text
    assert "01.01" in get_text
    assert "26" in get_text
    assert "<t:" in get_text
    assert thumbnails(get_card)[0].media.url == "https://avatar"

    get_no_year = bd.get_card(fake_bot, user, 1, 1, None, "en")  # ty: ignore[invalid-argument-type]
    assert "will be" not in text(get_no_year).lower()

    notify = bd.notify_card(fake_bot, user, 1, 26, "en")  # ty: ignore[invalid-argument-type]
    notify_text = text(notify)
    assert "Happy Birthday" in notify_text
    assert "26" in notify_text
    assert "@user" in notify_text
    assert "Today you turn 26!" in notify_text
    assert thumbnails(notify)[0].media.url == "https://avatar"
    assert not any(
        isinstance(item, discord.ui.Separator) for item in notify.walk_children()
    )

    notify_no_member = bd.notify_card(fake_bot, None, 1, None, "en")
    assert "<@1>" in text(notify_no_member)
    assert thumbnails(notify_no_member) == []
    assert "turn" not in text(notify_no_member).lower()


def test_birthday_list_pages(fake_bot, monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import date

    from sylvie.exceptions import AppError

    monkeypatch.setattr(bd, "_today", lambda: date(2026, 1, 1))

    guild = SimpleNamespace(get_member=lambda _: SimpleNamespace(mention="@user"))
    entries = [
        SimpleNamespace(user_id=1, day=2, month=1, year=2000),
        SimpleNamespace(user_id=2, day=1, month=1, year=None),
    ]
    pages = bd.list_pages(fake_bot, guild, entries, "en")  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    assert len(pages) == 1
    content = text(pages.render(0))
    assert content.index("@user") < content.rindex("@user")

    empty_guild = SimpleNamespace(get_member=lambda _: None)
    with pytest.raises(AppError) as exc:
        bd.list_pages(
            fake_bot,
            empty_guild,  # ty: ignore[invalid-argument-type]
            [SimpleNamespace(user_id=1)],  # ty: ignore[invalid-argument-type]
            "en",
        )
    assert exc.value.key == "birthday_none_set"
