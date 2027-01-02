from __future__ import annotations

from math import ceil
from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui.emojis import Emojis

from .card import Card
from .pages import Pages
from .semantic import info, success

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


def memory_list_card(
    facts: list[dict],
    page: int,
    total_pages: int,
    per_page: int,
    bot: Sylvie,
    locale: str,
) -> Card:
    start = page * per_page
    lines = []
    for i, fact in enumerate(facts[start : start + per_page], start=start + 1):
        text = fact["fact"]
        if len(text) > 190:
            text = text[:190].rstrip() + "…"
        lines.append(f"**{i}.** {text}")

    card = Card(accent=discord.Colour.blue())
    card.header(Emojis.NOTE, bot.t("commands.memory.list_title", locale))
    for line in lines:
        card.divider()
        card.text(line)
    card.divider()
    card.footer(
        bot.t(
            "commands.memory.list_footer",
            locale,
            page=page + 1,
            total_pages=total_pages,
            facts=len(facts),
        )
    )
    return card


def memory_pages(
    facts: list[dict],
    per_page: int,
    bot: Sylvie,
    locale: str,
) -> Pages:
    total_pages = max(1, ceil(len(facts) / per_page))
    return Pages(
        total_pages,
        lambda page: memory_list_card(facts, page, total_pages, per_page, bot, locale),
    )


def memory_fact_card(
    index: int,
    fact: dict,
    bot: Sylvie,
    locale: str,
) -> Card:
    card = Card(accent=discord.Colour.blue())
    card.header(
        Emojis.NOTE,
        bot.t("commands.memory.fact_title", locale, index=index),
    )
    card.divider()
    card.text(fact["fact"])
    card.divider()
    card.footer(bot.t("commands.memory.fact_footer", locale, added_at=fact["added_at"]))
    return card


def memory_empty_card(bot: Sylvie, locale: str) -> Card:
    return info(
        bot.t("commands.memory.empty", locale),
        bot.t("commands.memory.empty_desc", locale),
    )


def forget_card(
    bot: Sylvie,
    removed: int,
    invalid_ids: list[int],
    locale: str | None,
) -> Card:
    description = f"{Emojis.BROOM} " + bot.t(
        "commands.forget.removed",
        locale=locale,
        removed=removed,
    )
    extra: list[str] = []
    if invalid_ids:
        extra.append(
            f"{Emojis.WARNING} "
            + bot.t(
                "commands.forget.not_found",
                locale=locale,
                invalid_ids=", ".join(map(str, invalid_ids)),
            )
        )
    return success(
        title=bot.t("commands.forget.title", locale=locale),
        description=description,
        extra=extra,
    )
