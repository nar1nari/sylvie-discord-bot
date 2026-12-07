from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord
import pytest
from discord.ext import commands

from sylvie.bot.errors import responses
from sylvie.bot.errors.handler import GlobalErrorHandler, unwrap_error
from sylvie.bot.errors.tree import SylvieTree


def test_unwrap_error() -> None:
    inner = ValueError("inner")
    outer = RuntimeError("outer")
    outer.original = inner  # type: ignore[attr-defined]  # ty: ignore[missing-attribute]

    assert unwrap_error(outer) is inner


async def test_reply_to_interaction_fresh(fake_bot) -> None:
    target = Mock(spec=discord.Interaction)
    target.response = Mock()
    target.response.is_done.return_value = False
    target.response.send_message = AsyncMock()

    await responses.reply("title", target, "content")

    target.response.send_message.assert_awaited_once()


async def test_reply_to_interaction_done(fake_bot) -> None:
    target = Mock(spec=discord.Interaction)
    target.response = Mock()
    target.response.is_done.return_value = True
    target.followup = Mock(send=AsyncMock())

    await responses.reply("title", target, "content")

    target.followup.send.assert_awaited_once()


async def test_reply_to_message(fake_bot) -> None:
    target = Mock(spec=discord.Message)
    target.reply = AsyncMock()

    await responses.reply("title", target, "content")

    target.reply.assert_awaited_once()


async def test_reply_to_context(fake_bot) -> None:
    target = Mock(spec=commands.Context)
    target.reply = AsyncMock()

    await responses.reply("title", target, "content")

    target.reply.assert_awaited_once()


async def test_handler_ignores_command_not_found(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    reply = AsyncMock()
    monkeypatch.setattr("sylvie.bot.errors.handler.responses.reply", reply)
    monkeypatch.setattr("sylvie.bot.errors.handler.get_locale", lambda _: "en")
    handler = GlobalErrorHandler(fake_bot)  # type: ignore[arg-type]
    target = Mock(spec=commands.Context)

    await handler.handle(target, commands.CommandNotFound())

    reply.assert_not_awaited()


async def test_handler_converts_known_error(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    reply = AsyncMock()
    monkeypatch.setattr("sylvie.bot.errors.handler.responses.reply", reply)
    monkeypatch.setattr("sylvie.bot.errors.handler.get_locale", lambda _: "en")
    handler = GlobalErrorHandler(fake_bot)  # type: ignore[arg-type]
    target = Mock(spec=commands.Context)

    await handler.handle(target, commands.MissingPermissions(["kick_members"]))

    reply.assert_awaited_once()
    args = reply.await_args.args  # ty: ignore[missing-union-attribute]
    assert args[0] == fake_bot.t("errors.title", "en")
    assert "Kick Members" in args[2]


async def test_handler_unhandled_error(
    fake_bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    reply = AsyncMock()
    monkeypatch.setattr("sylvie.bot.errors.handler.responses.reply", reply)
    monkeypatch.setattr("sylvie.bot.errors.handler.get_locale", lambda _: "en")
    handler = GlobalErrorHandler(fake_bot)  # type: ignore[arg-type]
    target = Mock(spec=commands.Context)

    await handler.handle(target, ValueError("boom"))

    reply.assert_awaited_once()
    assert reply.await_args.args[2] == fake_bot.t("errors.unexpected", "en")  # ty: ignore[missing-union-attribute]


async def test_handler_context_delegates(fake_bot) -> None:
    handler = GlobalErrorHandler(fake_bot)  # type: ignore[arg-type]
    handler.handle = AsyncMock()  # type: ignore[method-assign]
    target = Mock(spec=commands.Context)
    error = commands.CommandError()

    await handler.handle_context_error(target, error)

    handler.handle.assert_awaited_once_with(target, error)


async def test_handler_interaction_delegates(fake_bot) -> None:
    from discord import app_commands

    handler = GlobalErrorHandler(fake_bot)  # type: ignore[arg-type]
    handler.handle = AsyncMock()  # type: ignore[method-assign]
    target = Mock(spec=discord.Interaction)
    error = app_commands.AppCommandError()

    await handler.handle_interaction_error(target, error)

    handler.handle.assert_awaited_once_with(target, error)


def _tree(client: SimpleNamespace) -> SylvieTree:
    return SylvieTree(client)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]


async def test_tree_uses_error_handler() -> None:
    error_handler = SimpleNamespace(handle_interaction_error=AsyncMock())
    client = SimpleNamespace(
        http=Mock(),
        _connection=SimpleNamespace(_command_tree=None),
        error_handler=error_handler,
    )
    tree = _tree(client)
    interaction = Mock(spec=discord.Interaction)
    error = Mock(spec=commands.CommandError)

    await tree.on_error(interaction, error)

    error_handler.handle_interaction_error.assert_awaited_once_with(interaction, error)


async def test_tree_without_handler_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    client = SimpleNamespace(
        http=Mock(),
        _connection=SimpleNamespace(_command_tree=None),
    )
    tree = _tree(client)
    interaction = Mock(spec=discord.Interaction)
    error = ValueError("boom")

    await tree.on_error(interaction, error)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    assert "Unhandled interaction error" in caplog.text
