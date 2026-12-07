from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import discord

from sylvie.bot.cogs.chatbot import Chatbot, _split_message
from sylvie.db.models import GuildSettings


def test_split_message_short() -> None:
    assert _split_message("hello") == ["hello"]


def test_split_message_empty() -> None:
    assert _split_message("") == []


def test_split_message_exact_limit() -> None:
    assert _split_message("a" * 10, limit=10) == ["a" * 10]


def test_split_message_prefers_newline() -> None:
    result = _split_message("hello\nworld", limit=8)

    assert result == ["hello", "world"]


def test_split_message_prefers_space() -> None:
    result = _split_message("hello world", limit=8)

    assert result == ["hello", "world"]


def test_split_message_long_word() -> None:
    result = _split_message("abcdefghij", limit=4)

    assert result == ["abcd", "efgh", "ij"]


def test_split_message_strips_whitespace() -> None:
    result = _split_message("hello   \n   world", limit=8)

    assert result == ["hello", "world"]


def test_config_from_none() -> None:
    assert Chatbot._config_from(None) is None


def test_config_from_incomplete() -> None:
    settings = GuildSettings(guild_id=1, ai_provider="openai")

    assert Chatbot._config_from(settings) is None


def test_config_from_complete() -> None:
    settings = GuildSettings(
        guild_id=1,
        ai_provider="openai",
        ai_model="gpt-4o-mini",
        ai_api_key="key",
    )

    config = Chatbot._config_from(settings)

    assert config is not None
    assert config.provider == "openai"
    assert config.model == "gpt-4o-mini"
    assert config.api_key == "key"
    assert config.litellm_model == "openai/gpt-4o-mini"


def _member(*role_ids: int) -> Mock:
    member = Mock(spec=discord.Member)
    member.roles = [SimpleNamespace(id=role_id) for role_id in role_ids]
    return member


def test_is_allowed_no_restrictions() -> None:
    settings = GuildSettings(guild_id=1, ai_channel_ids=[], ai_role_ids=[])

    assert Chatbot._is_allowed(settings, SimpleNamespace(id=10), _member()) is True


def test_is_allowed_non_member() -> None:
    settings = GuildSettings(guild_id=1, ai_channel_ids=[], ai_role_ids=[])
    author = Mock(spec=discord.User)

    assert Chatbot._is_allowed(settings, SimpleNamespace(id=10), author) is False


def test_is_allowed_channel_match_and_parent() -> None:
    settings = GuildSettings(guild_id=1, ai_channel_ids=[10], ai_role_ids=[])

    assert Chatbot._is_allowed(settings, SimpleNamespace(id=10), _member()) is True
    assert (
        Chatbot._is_allowed(
            settings,
            SimpleNamespace(id=11, parent_id=10),
            _member(),
        )
        is True
    )


def test_is_allowed_channel_mismatch() -> None:
    settings = GuildSettings(guild_id=1, ai_channel_ids=[10], ai_role_ids=[])

    assert Chatbot._is_allowed(settings, SimpleNamespace(id=99), _member()) is False


def test_is_allowed_role_match() -> None:
    settings = GuildSettings(guild_id=1, ai_channel_ids=[], ai_role_ids=[5])

    assert Chatbot._is_allowed(settings, SimpleNamespace(id=10), _member(5)) is True
    assert Chatbot._is_allowed(settings, SimpleNamespace(id=10), _member(6)) is False


def test_build_session_id() -> None:
    guild = SimpleNamespace(id=1)
    channel = SimpleNamespace(id=2)

    assert Chatbot._build_session_id(guild, channel) == "1:2"  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]


async def test_build_prompt_text(monkeypatch) -> None:
    chatbot = Chatbot(SimpleNamespace())  # ty: ignore[invalid-argument-type]
    author = SimpleNamespace(display_name="User", id=1)

    prompt = await chatbot._build_prompt(author, "2026-01-01 00:00:00", "hi", [])  # ty: ignore[invalid-argument-type]

    assert prompt == "[2026-01-01 00:00:00]<User:1>: hi"


async def test_build_prompt_with_reference(monkeypatch) -> None:
    chatbot = Chatbot(SimpleNamespace())  # ty: ignore[invalid-argument-type]
    author = SimpleNamespace(display_name="User", id=1)
    referenced = SimpleNamespace(
        created_at=datetime(2026, 1, 1, 12, 0, 0),
        author=SimpleNamespace(display_name="Other", id=2),
        content="original",
        attachments=[],
    )

    prompt = await chatbot._build_prompt(
        author,  # ty: ignore[invalid-argument-type]
        "2026-01-01 00:00:00",
        "hi",
        [],
        referenced,  # ty: ignore[invalid-argument-type]
    )

    assert "REPLY_TO: [2026-01-01 12:00:00]<Other:2>: original" in prompt
    assert prompt.endswith("[2026-01-01 00:00:00]<User:1>: hi")  # ty: ignore[missing-union-attribute]


async def test_attachment_parts(monkeypatch) -> None:
    async def fake_part(attachment):
        if attachment.filename == "bad":
            return None
        return {"type": "text", "text": attachment.filename}

    monkeypatch.setattr("sylvie.bot.cogs.chatbot.attachment_to_part", fake_part)
    chatbot = Chatbot(SimpleNamespace())  # ty: ignore[invalid-argument-type]

    parts = await chatbot._attachment_parts(
        [
            SimpleNamespace(url="u1", filename="good"),
            SimpleNamespace(url="u2", filename="bad"),
        ]  # ty: ignore[invalid-argument-type]
    )

    assert parts == [
        {"type": "text", "text": "[Attachment: u1]"},
        {"type": "text", "text": "good"},
        {"type": "text", "text": "[Failed Attachment: u2]"},
    ]
