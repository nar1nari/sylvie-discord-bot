from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

from sylvie.bot.ui import embeds
from sylvie.bot.ui.emojis import Emojis

if TYPE_CHECKING:
    from sylvie.bot import Sylvie

ITEMS_PER_PAGE = 5

CATEGORY_EMOJIS: dict[str, str] = {
    "fun": "party",
    "information": "info",
    "roleplay": "masks",
    "utilities": "utilities",
    "chatbot": "chatbot",
    "music": "music",
    "birthday": "cake",
    "moderation": "law",
    "settings": "settings",
}


@dataclass(frozen=True)
class HelpCommand:
    name: str
    mention: str
    description: str
    params: list[tuple[str, str, bool]]  # (name, description, required)
    nsfw: bool
    guild_only: bool
    permissions: list[str] | None


@dataclass(frozen=True)
class HelpCategory:
    name: str
    emoji: str
    emoji_key: str
    commands: list[HelpCommand]


def _app_commands_of(cog: commands.Cog) -> list[app_commands.Command]:
    found = [c for c in cog.walk_app_commands() if isinstance(c, app_commands.Command)]
    found += [
        c.app_command
        for c in cog.get_commands()
        if isinstance(c, commands.HybridCommand) and c.app_command
    ]
    unique = {c.qualified_name: c for c in found}
    return [unique[name] for name in sorted(unique)]


async def _describe(
    bot: Sylvie,
    command: app_commands.Command,
    locale: str,
    command_ids: dict[str, int],
) -> HelpCommand:
    if translator := bot.tree.translator:
        data = await command.get_translated_payload(bot.tree, translator)
    else:
        data = command.to_dict(bot.tree)

    def localized(item: dict, key: str) -> str:
        return item.get(f"{key}_localizations", {}).get(str(locale), item[key])

    root = command.root_parent or command
    name = command.qualified_name
    command_id = command_ids.get(root.name)

    root_data = root.to_dict(bot.tree)
    contexts = root_data["contexts"]
    guild_only = (
        contexts == [0] if contexts is not None else not root_data["dm_permission"]
    )
    perms = root.default_permissions

    return HelpCommand(
        name=f"/{name}",
        mention=f"</{name}:{command_id}>" if command_id else f"`/{name}`",
        description=localized(data, "description"),
        params=[
            (
                localized(p, "name"),
                localized(p, "description"),
                p.get("required", False),
            )
            for p in data.get("options", [])
        ],
        nsfw=command.nsfw or root.nsfw,
        guild_only=guild_only,
        permissions=None if perms is None else [p for p, on in perms if on],
    )


async def collect_categories(
    bot: Sylvie, locale: str, command_ids: dict[str, int]
) -> list[HelpCategory]:
    categories = []
    for _, cog in sorted(bot.cogs.items()):
        entries = [
            await _describe(bot, command, locale, command_ids)
            for command in _app_commands_of(cog)
        ]
        if entries:
            key = cog.qualified_name.lower()
            emoji_key = CATEGORY_EMOJIS.get(key, key)
            categories.append(
                HelpCategory(
                    name=cog.qualified_name,
                    emoji=Emojis.get(emoji_key),
                    emoji_key=emoji_key,
                    commands=entries,
                )
            )
    return categories


def _chunks(parts: list[str], limit: int = 1024) -> list[str]:
    chunks = [""]
    for part in parts:
        joined = f"{chunks[-1]}  {part}" if chunks[-1] else part
        if len(joined) <= limit:
            chunks[-1] = joined
        else:
            chunks.append(part)
    return chunks


def main_embed(
    bot: Sylvie, categories: list[HelpCategory], locale: str
) -> discord.Embed:
    embed = embeds.info(
        title=bot.t("commands.help.main_title", locale),
    )
    embed.set_thumbnail(url=Emojis.url("help"))
    for category in categories:
        for i, value in enumerate(_chunks([c.mention for c in category.commands])):
            embed.add_field(
                name=f"{category.emoji} {category.name}" if i == 0 else "\u200b",
                value=value,
                inline=False,
            )
    return embed


def page_count(category: HelpCategory) -> int:
    return max(1, -(-len(category.commands) // ITEMS_PER_PAGE))


def page_commands(category: HelpCategory, page: int) -> list[HelpCommand]:
    start = page * ITEMS_PER_PAGE
    return category.commands[start : start + ITEMS_PER_PAGE]


def category_embed(
    bot: Sylvie, category: HelpCategory, locale: str, page: int
) -> discord.Embed:
    lines = [
        f"{Emojis.ARROW_RIGHT} {c.mention}\n{c.description}"
        for c in page_commands(category, page)
    ]
    embed = embeds.info(
        title=bot.t(
            "commands.help.category_title",
            locale,
            category_name=category.name,
        ),
        description="\n\n".join(lines),
    )
    embed.set_thumbnail(
        url=Emojis.url(category.emoji_key if category.emoji_key else "help")
    )
    embed.set_footer(
        text=bot.t(
            "commands.help.category_footer",
            locale,
            page=page + 1,
            total_pages=page_count(category),
            total=len(category.commands),
        )
    )
    return embed


def command_embed(bot: Sylvie, command: HelpCommand, locale: str) -> discord.Embed:
    title = bot.t("commands.help.command_title", locale, command=command.name)
    embed = embeds.info(
        title=title,
        description=f"{command.mention}\n{command.description}",
    )
    embed.set_thumbnail(url=Emojis.url("help"))

    usage = [command.name]
    param_lines = []
    for name, description, required in command.params:
        bracket = f"<{name}>" if required else f"[{name}]"
        usage.append(bracket)
        param_lines.append(f"`{bracket}` — {description}")

    embed.add_field(
        name=f"{Emojis.CODE} {bot.t('commands.help.usage', locale)}",
        value=f"```\n{' '.join(usage)}\n```",
        inline=False,
    )
    if param_lines:
        embed.add_field(
            name=f"{Emojis.SLIDER} {bot.t('commands.help.parameters', locale)}",
            value="\n".join(param_lines)[:1024],
            inline=False,
        )
    restrictions = []
    if command.nsfw:
        restrictions.append(bot.t("commands.help.nsfw_only", locale))
    if command.guild_only:
        restrictions.append(bot.t("commands.help.guild_only", locale))
    if command.permissions is not None:
        names = ", ".join(
            p.replace("_", " ").title()
            for p in command.permissions or ["Administrator"]
        )
        restrictions.append(
            bot.t("commands.help.permissions", locale, permissions=names)
        )
    if restrictions:
        embed.add_field(
            name=f"{Emojis.WARNING} {bot.t('commands.help.restrictions', locale)}",
            value="\n".join(f"{Emojis.ARROW_RIGHT} {r}" for r in restrictions),
            inline=False,
        )

    embed.set_footer(text=bot.t("commands.help.command_footer", locale))
    return embed
