from collections.abc import Callable
from typing import Any

from discord import app_commands
from discord.ext import commands

from sylvie.exceptions import AppError


def _format_permissions(error: Any) -> dict[str, str]:
    perms = ", ".join(
        permission.replace("_", " ").title() for permission in error.missing_permissions
    )
    return {"perms": perms}


RULES: list[tuple[type[Exception], str, Callable[[Any], dict[str, Any]]]] = [
    (
        commands.MissingPermissions,
        "missing_perms",
        _format_permissions,
    ),
    (
        app_commands.MissingPermissions,
        "missing_perms",
        _format_permissions,
    ),
    (
        commands.BotMissingPermissions,
        "bot_missing_perms",
        _format_permissions,
    ),
    (
        app_commands.BotMissingPermissions,
        "bot_missing_perms",
        _format_permissions,
    ),
    (
        commands.CommandOnCooldown,
        "cooldown",
        lambda e: {"retry_after": f"{e.retry_after:.1f}"},
    ),
    (
        app_commands.CommandOnCooldown,
        "cooldown",
        lambda e: {"retry_after": f"{e.retry_after:.1f}"},
    ),
    (
        commands.RangeError,
        "invalid_range",
        lambda e: {"min": e.minimum, "max": e.maximum},
    ),
    (
        commands.NotOwner,
        "not_owner",
        lambda e: {},
    ),
    (
        commands.NoPrivateMessage,
        "no_dm",
        lambda e: {},
    ),
    (
        commands.MemberNotFound,
        "member_not_found",
        lambda e: {"member": e.argument},
    ),
    (
        commands.UserNotFound,
        "user_not_found",
        lambda e: {"user": e.argument},
    ),
    (
        commands.ChannelNotFound,
        "channel_not_found",
        lambda e: {"channel": e.argument},
    ),
    (
        commands.RoleNotFound,
        "role_not_found",
        lambda e: {"role": e.argument},
    ),
    (
        commands.MissingRequiredArgument,
        "missing_arg",
        lambda e: {"argument": e.param.name},
    ),
    (
        commands.NSFWChannelRequired,
        "nsfw_only",
        lambda e: {},
    ),
    (
        commands.BadArgument,
        "bad_argument",
        lambda e: {"argument": str(e)},
    ),
    (
        commands.CheckFailure,
        "check_failure",
        lambda e: {},
    ),
    (
        app_commands.CheckFailure,
        "check_failure",
        lambda e: {},
    ),
    (
        app_commands.CommandNotFound,
        "not_found",
        lambda e: {},
    ),
]


def convert_error(error: Exception) -> AppError | None:
    if isinstance(error, AppError):
        return error

    for error_type, key, get_kwargs in RULES:
        if isinstance(error, error_type):
            return AppError(key, **get_kwargs(error))

    return None
