from __future__ import annotations

import logging
from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock, Mock

import discord
import pytest
from sqlalchemy import select

from sylvie import db
from sylvie.bot.cogs import moderation as cm
from sylvie.bot.ui.components import moderation as me
from sylvie.bot.ui.components.pages import Pages
from sylvie.bot.ui.emojis import Emojis
from sylvie.db.models import ScheduledUnban, Warn
from sylvie.exceptions import AppError
from tests.bot.component_helpers import text


class FakeUser:
    def __init__(self, user_id: int, name: str) -> None:
        self.id = user_id
        self.name = name

    def __str__(self) -> str:
        return self.name


def _warn(
    warn_id: int = 1,
    reason: str = "spam",
    expires_at: datetime | None = None,
) -> Warn:
    return Warn(
        guild_id=1,
        warn_id=warn_id,
        user_id=2,
        moderator_id=3,
        reason=reason,
        created_at=datetime(2026, 1, 1, 12, 0),
        expires_at=expires_at,
    )


def test_timestamp() -> None:
    assert cm._timestamp(datetime(2026, 1, 1, 12)) == "<t:1767268800:R>"


def test_is_active_warning_forever() -> None:
    now = datetime(2026, 1, 1, 13)
    assert cm.is_active_warning(_warn(expires_at=None), now)


def test_is_active_warning_future() -> None:
    now = datetime(2026, 1, 1, 13)
    assert cm.is_active_warning(_warn(expires_at=now + timedelta(hours=1)), now)


def test_is_active_warning_expired() -> None:
    now = datetime(2026, 1, 1, 13)
    assert not cm.is_active_warning(_warn(expires_at=now - timedelta(hours=1)), now)


def test_build_unban_choices_filters() -> None:
    users = cast("list[discord.User]", [FakeUser(1, "Alice"), FakeUser(2, "Bob")])

    choices = cm.build_unban_choices(users, "ali")

    assert len(choices) == 1
    assert choices[0].name == "Alice (1)"
    assert choices[0].value == "1"


def test_build_unban_choices_matches_id() -> None:
    users = cast("list[discord.User]", [FakeUser(123, "Alice")])

    choices = cm.build_unban_choices(users, "123")

    assert choices[0].value == "123"


def test_build_unban_choices_limit() -> None:
    users = cast(
        "list[discord.User]",
        [FakeUser(i, f"User {i}") for i in range(cm.MAX_AUTOCOMPLETE_CHOICES + 5)],
    )

    choices = cm.build_unban_choices(users, "")

    assert len(choices) == cm.MAX_AUTOCOMPLETE_CHOICES


def _warns_pages(fake_bot, entries, get_member=lambda _: None) -> Pages:
    guild = cast(
        "discord.Guild",
        SimpleNamespace(get_member=get_member),
    )
    user = cast(
        "discord.User",
        SimpleNamespace(
            mention="@user",
            display_name="User",
            display_avatar=SimpleNamespace(url="https://avatar"),
        ),
    )

    return me.warns_pages(fake_bot, guild, user, entries, "en")


def test_warns_pages_forever(fake_bot) -> None:
    pages = _warns_pages(
        fake_bot,
        [_warn(reason="spam")],
        get_member=lambda _: SimpleNamespace(mention="@mod"),
    )

    assert len(pages) == 1
    card = pages.render(0)
    content = text(card)
    assert "User" in content
    assert "1. Warning #1" in content
    assert "By:" in content
    assert "**Reason:** spam" in content
    assert "Added:" in content
    assert "Expires:" in content
    assert f"{Emojis.AVATAR} " in content
    assert f"{Emojis.INFO} " in content
    assert f"{Emojis.CALENDAR} " in content
    assert f"{Emojis.HOURGLASS} **Expires:** never" in content
    assert "@mod" in content


def test_warns_pages_with_expiry_and_fallback_moderator(fake_bot) -> None:
    pages = _warns_pages(
        fake_bot,
        [_warn(reason="", expires_at=datetime(2026, 1, 2))],
    )

    content = text(pages.render(0))
    assert "<@3>" in content
    assert f"{Emojis.INFO} **Reason:** No reason provided." in content
    assert f"{Emojis.HOURGLASS} **Expires:** <t:" in content


def test_warns_pages_paginates(fake_bot) -> None:
    entries = [_warn(warn_id=i, reason="x" * 800) for i in range(10)]

    pages = _warns_pages(fake_bot, entries)

    assert len(pages) > 1


def test_warns_pages_separators_and_numbering(fake_bot) -> None:
    pages = _warns_pages(
        fake_bot,
        [_warn(warn_id=9, reason="flam"), _warn(warn_id=5)],
    )

    card = pages.render(0)
    content = text(card)
    separators = [
        item for item in card.walk_children() if isinstance(item, discord.ui.Separator)
    ]

    assert len(separators) == 2
    assert "1. Warning #5" in content
    assert "2. Warning #9" in content
    assert content.index("Warning #5") < content.index("Warning #9")


def test_moderation_detail_lines(fake_bot) -> None:
    assert (
        cm._reason_detail(fake_bot, "spam", "en") == f"{Emojis.INFO} **Reason:** spam"
    )
    assert (
        cm._expires_detail(fake_bot, "<t:1:R>", "en")
        == f"{Emojis.HOURGLASS} **Expires:** <t:1:R>"
    )


def test_format_reason_default(fake_bot) -> None:
    cog = cm.Moderation(fake_bot)

    reason = cog.format_reason(
        None, cast("discord.User", SimpleNamespace(display_name="mod"))
    )

    assert reason == "- (by: mod)"


def test_format_reason_includes_author(fake_bot) -> None:
    cog = cm.Moderation(fake_bot)

    reason = cog.format_reason(
        "spam", cast("discord.User", SimpleNamespace(display_name="mod"))
    )

    assert reason == "spam (by: mod)"


def test_format_reason_truncates(fake_bot) -> None:
    cog = cm.Moderation(fake_bot)

    reason = cog.format_reason(
        "x" * 600, cast("discord.User", SimpleNamespace(display_name="mod"))
    )

    assert len(reason) == 512


def _member(member_id: int, top_role: int = 0) -> Mock:
    member = Mock(spec=discord.Member)
    member.id = member_id
    member.top_role = top_role
    member.display_name = f"u{member_id}"
    member.mention = f"<@{member_id}>"
    member.kick = AsyncMock()
    member.ban = AsyncMock()
    member.timeout = AsyncMock()
    member.is_timed_out = Mock(return_value=True)
    return member


def _guild(guild_id: int = 1) -> SimpleNamespace:
    return SimpleNamespace(
        id=guild_id,
        owner_id=100,
        me=_member(999),
        fetch_ban=AsyncMock(return_value=object()),
        unban=AsyncMock(),
        get_member=Mock(return_value=None),
    )


def _interaction(author: Mock, guild: SimpleNamespace) -> SimpleNamespace:
    return SimpleNamespace(
        user=author,
        guild=guild,
        locale=SimpleNamespace(value="en"),
        response=SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock()),
        followup=SimpleNamespace(send=AsyncMock()),
    )


def _author() -> Mock:
    author = _member(1, top_role=10)
    author.guild = _guild()
    return author


def test_can_moderate_self(fake_bot) -> None:
    cog = cm.Moderation(fake_bot)
    author = _author()

    with pytest.raises(AppError) as exc:
        cog.can_moderate_user(author, author)

    assert exc.value.key == "mod_self"


def test_can_moderate_owner(fake_bot) -> None:
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(100)

    with pytest.raises(AppError) as exc:
        cog.can_moderate_user(author, target)

    assert exc.value.key == "mod_owner"


def test_can_moderate_bot(fake_bot) -> None:
    cog = cm.Moderation(fake_bot)
    author = _author()

    with pytest.raises(AppError) as exc:
        cog.can_moderate_user(author, author.guild.me)

    assert exc.value.key == "mod_me"


def test_can_moderate_equal_role(fake_bot) -> None:
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(2, top_role=10)

    with pytest.raises(AppError) as exc:
        cog.can_moderate_user(author, target)

    assert exc.value.key == "mod_role_greater"


def test_can_moderate_owner_bypasses_role_check(fake_bot) -> None:
    cog = cm.Moderation(fake_bot)
    author = _member(100, top_role=0)
    author.guild = _guild()
    target = _member(2, top_role=99)

    assert cog.can_moderate_user(author, target) is True


async def test_kick_sends_success(fake_bot, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(2)
    interaction = _interaction(author, author.guild)

    await cm.Moderation.kick.callback(cog, interaction, target, reason="spam")

    target.kick.assert_awaited_once()
    interaction.response.defer.assert_awaited_once()
    interaction.followup.send.assert_awaited_once()


async def test_kick_rejects_higher_role(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(2, top_role=10)

    with pytest.raises(AppError) as exc:
        await cm.Moderation.kick.callback(
            cog, _interaction(author, author.guild), target, reason=None
        )

    assert exc.value.key == "mod_role_greater"
    target.kick.assert_not_awaited()


class FakeChannel:
    def __init__(self) -> None:
        self.purge = AsyncMock(return_value=[1, 2])


async def test_clear_forwards_reason(fake_bot, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    monkeypatch.setattr(cm, "PURGEABLE_CHANNELS", (FakeChannel,))
    cog = cm.Moderation(fake_bot)
    author = _author()
    interaction = _interaction(author, author.guild)
    interaction.channel = FakeChannel()
    message = SimpleNamespace(delete=AsyncMock())
    interaction.followup.send = AsyncMock(return_value=message)

    await cm.Moderation.clear.callback(cog, interaction, 10, reason="spam")

    interaction.channel.purge.assert_awaited_once()
    assert "spam (by: u1)" in interaction.channel.purge.call_args.kwargs["reason"]
    message.delete.assert_awaited_once_with(delay=5)


async def test_clear_unsupported_channel(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    interaction = _interaction(author, author.guild)
    interaction.channel = SimpleNamespace()

    with pytest.raises(AppError) as exc:
        await cm.Moderation.clear.callback(cog, interaction, 10, reason=None)

    assert exc.value.key == "clear_unsupported_channel"


async def test_ban_with_duration_schedules_unban(
    db_config, fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(2)
    interaction = _interaction(author, author.guild)

    await cm.Moderation.ban.callback(cog, interaction, target, "1h", reason="spam")

    target.ban.assert_awaited_once()
    interaction.response.defer.assert_awaited_once()
    interaction.followup.send.assert_awaited_once()
    async with db.get_session() as session:
        entry = await session.get(ScheduledUnban, (author.guild.id, target.id))

    assert entry is not None
    assert entry.reason == "spam (by: u1)"


async def test_unban_cancels_scheduled_unban(
    db_config, fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    interaction = _interaction(author, author.guild)

    async with db.session_factory.begin() as session:
        await db.get_guild_settings(session, author.guild.id)
        session.add(
            ScheduledUnban(
                guild_id=author.guild.id,
                user_id=2,
                expires_at=datetime(2026, 1, 1),
                reason="temp",
            )
        )

    await cm.Moderation.unban.callback(cog, interaction, "2")

    interaction.guild.unban.assert_awaited_once()
    interaction.response.defer.assert_awaited_once()
    interaction.followup.send.assert_awaited_once()
    async with db.get_session() as session:
        entry = await session.get(ScheduledUnban, (author.guild.id, 2))

    assert entry is None


async def test_warn_uses_per_guild_sequence(
    db_config, fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(2)

    await cm.Moderation.warn.callback(
        cog, _interaction(author, author.guild), target, None, reason="first"
    )
    await cm.Moderation.warn.callback(
        cog, _interaction(author, author.guild), target, "1h", reason="second"
    )

    async with db.get_session() as session:
        warnings = list(await session.scalars(select(Warn).order_by(Warn.warn_id)))

    assert [warning.warn_id for warning in warnings] == [1, 2]
    assert warnings[0].expires_at is None
    assert warnings[1].expires_at is not None


async def test_active_warnings_excludes_expired(db_config, fake_bot) -> None:
    cog = cm.Moderation(fake_bot)
    now = datetime(2026, 1, 1, 12)
    await cog._add_warning(1, 2, 3, "old", now - timedelta(hours=1))
    await cog._add_warning(1, 2, 3, "future", now + timedelta(hours=1))
    await cog._add_warning(1, 2, 3, "forever", None)

    entries = await cog._active_warnings(1, 2, now)

    assert {entry.reason for entry in entries} == {"future", "forever"}
    assert [entry.warn_id for entry in entries] == sorted(
        entry.warn_id for entry in entries
    )


async def test_remwarn_removes_only_guild_warning(
    db_config, fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    await cog._add_warning(1, 2, 3, "guild one", None)
    await cog._add_warning(2, 2, 3, "guild two", None)

    interaction = _interaction(author, author.guild)
    await cm.Moderation.remwarn.callback(cog, interaction, 1)

    interaction.response.defer.assert_awaited_once()
    interaction.followup.send.assert_awaited_once()
    card = interaction.followup.send.call_args.kwargs["view"].card
    assert "<@2>" in text(card)
    assert "warning #1" in text(card)
    async with db.get_session() as session:
        remaining = list(await session.scalars(select(Warn)))

    assert [(warning.guild_id, warning.warn_id) for warning in remaining] == [(2, 1)]

    with pytest.raises(AppError) as exc:
        await cm.Moderation.remwarn.callback(cog, _interaction(author, author.guild), 1)

    assert exc.value.key == "warn_not_found"


async def _scheduled_unban(
    guild_id: int = 1,
    user_id: int = 2,
    expires_at: datetime = datetime(2026, 1, 1),
) -> None:
    async with db.session_factory.begin() as session:
        await db.get_guild_settings(session, guild_id)
        session.add(
            ScheduledUnban(
                guild_id=guild_id,
                user_id=user_id,
                expires_at=expires_at,
                reason="temp",
            )
        )


async def test_ban_rejects_zero_duration(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(2)
    interaction = _interaction(author, author.guild)

    with pytest.raises(AppError) as exc:
        await cm.Moderation.ban.callback(cog, interaction, target, "0", reason=None)

    assert exc.value.key == "invalid_duration"
    target.ban.assert_not_awaited()
    interaction.response.defer.assert_not_awaited()


async def test_ban_writes_schedule_before_banning(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(2)
    interaction = _interaction(author, author.guild)
    calls: list[str] = []

    async def schedule(*_: object) -> None:
        calls.append("schedule")

    async def ban(*_: object, **__: object) -> None:
        calls.append("ban")

    monkeypatch.setattr(cog, "_schedule_unban", schedule)
    target.ban = AsyncMock(side_effect=ban)

    await cm.Moderation.ban.callback(cog, interaction, target, "1h", reason=None)

    assert calls == ["schedule", "ban"]


async def test_ban_keeps_schedule_when_ban_fails(
    db_config, fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(2)
    interaction = _interaction(author, author.guild)
    target.ban = AsyncMock(side_effect=RuntimeError("boom"))

    with pytest.raises(RuntimeError):
        await cm.Moderation.ban.callback(cog, interaction, target, "1h", reason=None)

    async with db.get_session() as session:
        entry = await session.get(ScheduledUnban, (author.guild.id, target.id))

    assert entry is not None


async def test_ban_does_not_ban_when_schedule_fails(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(2)
    interaction = _interaction(author, author.guild)
    monkeypatch.setattr(cog, "_schedule_unban", AsyncMock(side_effect=RuntimeError))

    with pytest.raises(RuntimeError):
        await cm.Moderation.ban.callback(cog, interaction, target, "1h", reason=None)

    target.ban.assert_not_awaited()


async def test_unban_cancels_schedule_after_api(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    interaction = _interaction(author, author.guild)
    calls: list[str] = []

    async def cancel(*_: object) -> None:
        calls.append("cancel")

    async def unban(*_: object, **__: object) -> None:
        calls.append("unban")

    monkeypatch.setattr(cog, "_cancel_unban", cancel)
    interaction.guild.unban = AsyncMock(side_effect=unban)

    await cm.Moderation.unban.callback(cog, interaction, "2")

    assert calls == ["unban", "cancel"]


async def test_mute_defers_and_uses_followup(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(2)
    interaction = _interaction(author, author.guild)

    await cm.Moderation.mute.callback(cog, interaction, target, "10m", reason=None)

    target.timeout.assert_awaited_once()
    interaction.response.defer.assert_awaited_once()
    interaction.followup.send.assert_awaited_once()


async def test_unmute_defers_and_uses_followup(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cm, "get_locale", lambda _: "en")
    cog = cm.Moderation(fake_bot)
    author = _author()
    target = _member(2)
    interaction = _interaction(author, author.guild)

    await cm.Moderation.unmute.callback(cog, interaction, target)

    target.timeout.assert_awaited_once_with(None, reason="- (by: u1)")
    interaction.response.defer.assert_awaited_once()
    interaction.followup.send.assert_awaited_once()


async def test_process_due_unbans_removes_entry(
    db_config, fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    cog = cm.Moderation(fake_bot)
    await _scheduled_unban()
    guild = SimpleNamespace(id=1, unban=AsyncMock())
    monkeypatch.setattr(fake_bot, "get_guild", lambda _: guild, raising=False)

    await cog._process_due_unbans()

    guild.unban.assert_awaited_once()
    async with db.get_session() as session:
        entry = await session.get(ScheduledUnban, (1, 2))

    assert entry is None


async def test_process_due_unbans_keeps_entry_without_guild(
    db_config, fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    cog = cm.Moderation(fake_bot)
    await _scheduled_unban()
    monkeypatch.setattr(fake_bot, "get_guild", lambda _: None, raising=False)

    await cog._process_due_unbans()

    async with db.get_session() as session:
        entry = await session.get(ScheduledUnban, (1, 2))

    assert entry is not None


async def test_process_unbans_logs_db_errors(
    fake_bot, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    cog = cm.Moderation(fake_bot)

    async def fail() -> None:
        raise RuntimeError("db down")

    monkeypatch.setattr(cog, "_process_due_unbans", fail)

    with caplog.at_level(logging.ERROR, logger=cm.log.name):
        await cm.Moderation.process_unbans.coro(cog)

    assert "Failed to process scheduled unbans" in caplog.text


async def test_on_member_unban_removes_schedule_and_cache(db_config, fake_bot) -> None:
    cog = cm.Moderation(fake_bot)
    await _scheduled_unban()
    cog._ban_cache[1] = (0.0, [])
    guild = cast("discord.Guild", SimpleNamespace(id=1))
    user = cast("discord.User", SimpleNamespace(id=2))

    await cm.Moderation.on_member_unban(cog, guild, user)

    assert 1 not in cog._ban_cache
    async with db.get_session() as session:
        entry = await session.get(ScheduledUnban, (1, 2))

    assert entry is None


def _bans_guild(users: list[discord.User]) -> SimpleNamespace:
    async def bans(limit: int = 1000) -> object:
        for user in users:
            yield SimpleNamespace(user=user)

    return SimpleNamespace(id=1, bans=Mock(side_effect=bans))


async def test_unban_autocomplete_caches_bans(fake_bot) -> None:
    cog = cm.Moderation(fake_bot)
    users = cast("list[discord.User]", [FakeUser(1, "Alice")])
    guild = _bans_guild(users)
    interaction = cast("discord.Interaction", SimpleNamespace(guild=guild))

    await cm.Moderation.unban_autocomplete(cog, interaction, "")
    await cm.Moderation.unban_autocomplete(cog, interaction, "ali")

    assert guild.bans.call_count == 1


async def test_unban_autocomplete_refreshes_expired_cache(fake_bot) -> None:
    cog = cm.Moderation(fake_bot)
    users = cast("list[discord.User]", [FakeUser(1, "Alice")])
    guild = _bans_guild(users)
    interaction = cast("discord.Interaction", SimpleNamespace(guild=guild))
    cog._ban_cache[1] = (-1000.0, users)

    await cm.Moderation.unban_autocomplete(cog, interaction, "ali")

    assert guild.bans.call_count == 1
