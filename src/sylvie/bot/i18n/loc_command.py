from __future__ import annotations

import inspect
from typing import Any

from discord import app_commands
from discord.ext import commands

from sylvie.i18n import instance
from sylvie.i18n.catalog import Catalog

_SKIP = {"self", "ctx", "interaction"}


def _catalog() -> Catalog:
    catalog = instance.CATALOG

    if catalog is None:
        raise RuntimeError("Catalog has not been initialized")

    return catalog


def _en(key: str) -> str:
    node = _catalog().lookup(key)

    if node is None:
        return key

    return str(node.get("en") or key)


def _with_translated_aliases(
    cmd_name: str, name_key: str, explicit_aliases: list[str] | None
) -> list[str]:
    aliases = list(explicit_aliases or [])
    seen = {cmd_name.lower(), *(alias.lower() for alias in aliases)}

    for name in _catalog().translated_names(name_key):
        if name.lower() not in seen:
            seen.add(name.lower())
            aliases.append(name)

    return aliases


def _loc_path(parent: app_commands.Group | None, name: str) -> tuple[str, ...]:
    parent_path = parent.extras.get("loc_path", ()) if parent else ()
    return parent_path + (name,)


def _param_key_map(func: Any, prefix: str, overrides: dict[str, str]) -> dict[str, str]:
    params = [p for p in inspect.signature(func).parameters if p not in _SKIP]
    return {p: overrides.get(p, f"{prefix}.params.{p}") for p in params}


def _describe_params(func: Any, param_key_map: dict[str, str]) -> Any:
    if param_key_map:
        describes = {
            p: app_commands.locale_str(
                _en(f"{key}.description"), key=f"{key}.description"
            )
            for p, key in param_key_map.items()
        }
        renames = {
            p: app_commands.locale_str(p, key=f"{key}.name")
            for p, key in param_key_map.items()
        }
        func = app_commands.describe(**describes)(func)
        func = app_commands.rename(**renames)(func)

    return func


def loc_command(
    name: str | None = None,
    *,
    param_keys: dict[str, str] | None = None,
    **kwargs: Any,
):
    def decorator(func: Any):
        cmd_name = name or func.__name__
        prefix = f"commands.{cmd_name}"
        overrides = param_keys or {}
        param_key_map = _param_key_map(func, prefix, overrides)

        func = _describe_params(func, param_key_map)

        kwargs.pop("aliases", None)
        extras = kwargs.pop("extras", {})
        extras["param_keys"] = param_key_map

        return app_commands.command(
            name=app_commands.locale_str(
                cmd_name, key=f"{prefix}.name", default=cmd_name
            ),
            description=app_commands.locale_str(
                _en(f"{prefix}.description"), key=f"{prefix}.description"
            ),
            extras=extras,
            **kwargs,
        )(func)

    return decorator


def loc_hybrid_command(
    name: str | None = None,
    *,
    param_keys: dict[str, str] | None = None,
    **kwargs: Any,
):
    def decorator(func: Any):
        cmd_name = name or func.__name__
        prefix = f"commands.{cmd_name}"
        overrides = param_keys or {}
        param_key_map = _param_key_map(func, prefix, overrides)

        func = _describe_params(func, param_key_map)

        kwargs["aliases"] = _with_translated_aliases(
            cmd_name,
            f"{prefix}.name",
            kwargs.pop("aliases", None),
        )
        extras = kwargs.pop("extras", {})
        extras["param_keys"] = param_key_map
        kwargs["extras"] = extras

        return commands.hybrid_command(
            name=app_commands.locale_str(
                cmd_name, key=f"{prefix}.name", default=cmd_name
            ),
            description=app_commands.locale_str(
                _en(f"{prefix}.description"), key=f"{prefix}.description"
            ),
            **kwargs,
        )(func)

    return decorator


def loc_group(
    name: str | None = None,
    *,
    parent: app_commands.Group | None = None,
    **kwargs: Any,
):
    def decorator(func: Any):
        lost = (
            "__discord_app_commands_guild_only__",
            "__discord_app_commands_default_permissions__",
            "__discord_app_commands_checks__",
        )
        if any(hasattr(func, attr) for attr in lost):
            raise TypeError(
                f"{func.__name__}: decorators under loc_group are ignored, "
                "pass guild_only/default_permissions as arguments"
            )
        cmd_name = name or func.__name__
        path = _loc_path(parent, cmd_name)
        prefix = "commands." + ".".join(path)

        kwargs.pop("aliases", None)
        extras = {**kwargs.pop("extras", {}), "loc_path": path}

        return app_commands.Group(
            name=app_commands.locale_str(
                cmd_name, key=f"{prefix}.name", default=cmd_name
            ),
            description=app_commands.locale_str(
                _en(f"{prefix}.description"), key=f"{prefix}.description"
            ),
            parent=parent,
            extras=extras,
            **kwargs,
        )

    return decorator


def loc_sub(
    parent: app_commands.Group,
    name: str | None = None,
    *,
    param_keys: dict[str, str] | None = None,
    **kwargs: Any,
):
    def decorator(func: Any):
        cmd_name = name or func.__name__
        prefix = "commands." + ".".join(_loc_path(parent, cmd_name))
        overrides = param_keys or {}
        param_key_map = _param_key_map(func, prefix, overrides)

        func = _describe_params(func, param_key_map)

        kwargs.pop("aliases", None)
        extras = kwargs.pop("extras", {})
        extras["param_keys"] = param_key_map

        return parent.command(
            name=app_commands.locale_str(
                cmd_name, key=f"{prefix}.name", default=cmd_name
            ),
            description=app_commands.locale_str(
                _en(f"{prefix}.description"), key=f"{prefix}.description"
            ),
            extras=extras,
            **kwargs,
        )(func)

    return decorator
