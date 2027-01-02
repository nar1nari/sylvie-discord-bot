from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import discord
import pytest
from discord.ext import commands

from sylvie.bot.i18n import get_locale
from sylvie.bot.i18n.translator import DiscordTranslator
from sylvie.i18n.translator import Translator


def _bot(default_locale: str = "en") -> Mock:
    bot = Mock()
    bot.config.default_locale = default_locale
    return bot


def test_locale_from_context_interaction() -> None:
    ctx = Mock(spec=commands.Context)
    ctx.interaction = SimpleNamespace(locale=SimpleNamespace(value="ru-RU"))
    ctx.bot = _bot()

    assert get_locale(ctx) == "ru"


def test_locale_from_context_guild() -> None:
    ctx = Mock(spec=commands.Context)
    ctx.interaction = None
    ctx.guild = SimpleNamespace(preferred_locale=SimpleNamespace(value="de-DE"))
    ctx.bot = _bot()

    assert get_locale(ctx) == "de"


def test_locale_from_context_fallback() -> None:
    ctx = Mock(spec=commands.Context)
    ctx.interaction = None
    ctx.guild = None
    ctx.bot = _bot("en")

    assert get_locale(ctx) == "en"


def test_locale_from_interaction() -> None:
    interaction = Mock(spec=discord.Interaction)
    interaction.locale = SimpleNamespace(value="ru")

    assert get_locale(interaction) == "ru"


def test_locale_from_message_guild() -> None:
    message = Mock(spec=discord.Message)
    message.guild = SimpleNamespace(preferred_locale=SimpleNamespace(value="de"))

    assert get_locale(message) == "de"


def test_locale_from_message_without_guild() -> None:
    client = _bot("ru")
    message = Mock(spec=discord.Message)
    message.guild = None
    message._state._get_client.return_value = client

    assert get_locale(message) == "ru"


async def test_discord_translator_translates(translator: Translator) -> None:
    discord_translator = DiscordTranslator(translator)
    string = SimpleNamespace(extras={"key": "commands.ping.pinging_title"}, message="x")

    result = await discord_translator.translate(
        string,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        SimpleNamespace(value="en"),  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        None,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    )

    assert result is not None
    assert result != "x"


async def test_discord_translator_returns_none_for_default(
    translator: Translator,
) -> None:
    discord_translator = DiscordTranslator(translator)
    string = SimpleNamespace(
        extras={"key": "missing.key", "default": "fallback"}, message="fallback"
    )

    result = await discord_translator.translate(
        string,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        SimpleNamespace(value="en"),  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        None,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    )

    assert result is None


async def test_discord_translator_uses_message_without_key(
    translator: Translator,
) -> None:
    discord_translator = DiscordTranslator(translator)
    string = SimpleNamespace(extras={}, message="missing.key")

    result = await discord_translator.translate(
        string,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        SimpleNamespace(value="en"),  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        None,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    )

    assert result is None


@pytest.mark.parametrize("locale", ["en", "ru"])
async def test_discord_translator_real_keys(
    translator: Translator, locale: str
) -> None:
    discord_translator = DiscordTranslator(translator)
    string = SimpleNamespace(extras={"key": "commands.ping.pinging_title"}, message="x")

    result = await discord_translator.translate(
        string,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        SimpleNamespace(value=locale),  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        None,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    )

    assert result
