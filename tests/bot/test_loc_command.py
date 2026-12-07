from __future__ import annotations

from typing import Any

import pytest
from discord import app_commands
from discord.ext import commands

from sylvie.bot.i18n import loc_command as lc
from sylvie.i18n import instance


def test_en_returns_english(catalog) -> None:
    assert lc._en("commands.ping.description")


def test_en_missing_returns_key(catalog) -> None:
    assert lc._en("missing.key") == "missing.key"


def test_catalog_requires_initialization(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(instance, "CATALOG", None)

    with pytest.raises(RuntimeError, match="initialized"):
        lc._en("x")


def test_with_translated_aliases(catalog) -> None:
    aliases = lc._with_translated_aliases("ping", "commands.ping.name", ["p"])

    assert "p" in aliases
    assert "ping" not in aliases


def test_param_key_map() -> None:
    async def command(self, ctx, interaction, query: str) -> None:
        pass

    assert lc._param_key_map(command, "commands.x", {}) == {
        "query": "commands.x.params.query"
    }
    assert lc._param_key_map(command, "commands.x", {"query": "custom"}) == {
        "query": "custom"
    }


def test_loc_path() -> None:
    assert lc._loc_path(None, "x") == ("x",)
    parent = app_commands.Group(name="p", description="p")
    parent.extras["loc_path"] = ("root", "p")

    assert lc._loc_path(parent, "x") == ("root", "p", "x")


def test_loc_command(catalog) -> None:
    @lc.loc_command()
    async def ping(interaction: Any) -> None:
        pass

    assert isinstance(ping, app_commands.Command)
    assert ping.extras["param_keys"] == {}


def test_loc_command_with_param(catalog) -> None:
    @lc.loc_command()
    async def test(interaction: Any, query: str) -> None:
        pass

    assert test.extras["param_keys"] == {"query": "commands.test.params.query"}


def test_loc_hybrid_command(catalog) -> None:
    @lc.loc_hybrid_command()
    async def ping(ctx: Any) -> None:
        pass

    assert isinstance(ping, commands.HybridCommand)


def test_loc_group(catalog) -> None:
    @lc.loc_group("rp")
    async def group(interaction: Any) -> None:
        pass

    assert isinstance(group, app_commands.Group)
    assert group.extras["loc_path"] == ("rp",)


def test_loc_group_rejects_lost_decorators(catalog) -> None:
    async def group(interaction: Any) -> None:
        pass

    group.__discord_app_commands_guild_only__ = True  # type: ignore[attr-defined]  # ty: ignore[missing-attribute]

    with pytest.raises(TypeError, match="decorators under loc_group"):
        lc.loc_group("rp")(group)


def test_loc_sub(catalog) -> None:
    parent = app_commands.Group(name="rp", description="rp")
    parent.extras["loc_path"] = ("rp",)

    @lc.loc_sub(parent, "hug")
    async def hug(interaction: Any, target: str) -> None:
        pass

    assert isinstance(hug, app_commands.Command)
    assert hug.extras["param_keys"] == {"target": "commands.rp.hug.params.target"}
