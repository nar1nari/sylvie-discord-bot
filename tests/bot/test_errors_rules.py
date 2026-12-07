from __future__ import annotations

import pytest
from discord import app_commands
from discord.ext import commands

from sylvie.bot.errors.rules import convert_error
from sylvie.exceptions import AppError


def test_app_error_passthrough() -> None:
    error = AppError("boom")

    assert convert_error(error) is error


@pytest.mark.parametrize(
    ("error", "key", "kwargs"),
    [
        (
            commands.MissingPermissions(["kick_members"]),
            "missing_perms",
            {"perms": "Kick Members"},
        ),
        (
            app_commands.MissingPermissions(["manage_guild"]),
            "missing_perms",
            {"perms": "Manage Guild"},
        ),
        (
            commands.BotMissingPermissions(["ban_members"]),
            "bot_missing_perms",
            {"perms": "Ban Members"},
        ),
        (
            commands.CommandOnCooldown(
                commands.Cooldown(1, 60), 5.55, commands.BucketType.user
            ),
            "cooldown",
            {"retry_after": "5.5"},
        ),
        (commands.RangeError(5, 1, 3), "invalid_range", {"min": 1, "max": 3}),
        (commands.NotOwner(), "not_owner", {}),
        (commands.NoPrivateMessage(), "no_dm", {}),
        (commands.MemberNotFound("member"), "member_not_found", {"member": "member"}),
        (commands.UserNotFound("user"), "user_not_found", {"user": "user"}),
        (
            commands.ChannelNotFound("channel"),
            "channel_not_found",
            {"channel": "channel"},
        ),
        (commands.RoleNotFound("role"), "role_not_found", {"role": "role"}),
        (
            commands.MissingRequiredArgument(
                type("Param", (), {"displayed_name": None, "name": "arg"})()  # ty: ignore[invalid-argument-type]
            ),
            "missing_arg",
            {"argument": "arg"},
        ),
        (commands.BadArgument("bad"), "bad_argument", {"argument": "bad"}),
        (commands.CheckFailure(), "check_failure", {}),
        (app_commands.CheckFailure(), "check_failure", {}),
        (app_commands.CommandNotFound("x", []), "not_found", {}),
    ],
)
def test_rule_mapping(error: Exception, key: str, kwargs: dict[str, object]) -> None:
    converted = convert_error(error)

    assert converted is not None
    assert converted.key == key
    assert converted.kwargs == kwargs


def test_unknown_error_returns_none() -> None:
    assert convert_error(ValueError("x")) is None
