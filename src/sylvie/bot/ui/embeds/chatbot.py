from __future__ import annotations

from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui import embeds
from sylvie.bot.ui.emojis import Emojis

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


def memory_list(
    facts: list[dict],
    page: int,
    total_pages: int,
    per_page: int,
    bot: Sylvie,
    locale: str,
) -> discord.Embed:
    start = page * per_page
    lines = []
    for i, f in enumerate(facts[start : start + per_page], start=start + 1):
        text = f["fact"]
        if len(text) > 190:
            text = text[:190].rstrip() + "…"
        lines.append(f"**{i}.** {text}")

    e = embeds.info(
        title=f"{Emojis.NOTE} {bot.t('commands.memory.list_title', locale)}",
        description="\n".join(lines)
        if lines
        else bot.t("commands.memory.empty_desc", locale),
    )
    e.set_footer(
        text=bot.t(
            "commands.memory.list_footer",
            locale,
            page=page + 1,
            total_pages=total_pages,
            facts=len(facts),
        )
    )
    return e


def memory_fact(index: int, fact: dict, bot: Sylvie, locale: str) -> discord.Embed:
    e = embeds.info(
        title=f"{Emojis.NOTE} {bot.t('commands.memory.fact_title', locale, index=index)}",
        description=fact["fact"],
    )
    e.set_footer(
        text=bot.t("commands.memory.fact_footer", locale, added_at=fact["added_at"])
    )
    return e
