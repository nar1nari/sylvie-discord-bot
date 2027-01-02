from __future__ import annotations

from collections.abc import Sequence

import discord

from sylvie.bot.ui.emojis import Emojis

from .card import Card


def _semantic(
    *,
    title: str | None,
    description: str | None,
    emoji: str | None,
    colour: discord.Colour,
    character: str | None = None,
    footer: str | None = None,
    extra: Sequence[str] = (),
) -> Card:
    card = Card(accent=colour)
    thumbnail = Emojis.url(character, size=256) if character else None

    if title:
        heading = f"## {emoji} {title}" if emoji else f"## {title}"
        if thumbnail and description:
            card.add_item(
                discord.ui.Section(
                    discord.ui.TextDisplay(heading),
                    discord.ui.TextDisplay(description),
                    accessory=discord.ui.Thumbnail(thumbnail),
                )
            )
        else:
            card.header(emoji, title, thumbnail=thumbnail)
            if description:
                card.divider()
                card.text(description)
    elif description:
        if thumbnail:
            card.add_item(
                discord.ui.Section(
                    discord.ui.TextDisplay(description),
                    accessory=discord.ui.Thumbnail(thumbnail),
                )
            )
        else:
            card.text(description)

    for block in extra:
        if block:
            card.divider()
            card.text(block)

    if footer:
        card.divider()
        card.footer(footer)

    return card


def success(
    title: str | None = None,
    description: str | None = None,
    *,
    footer: str | None = None,
    extra: Sequence[str] = (),
) -> Card:
    return _semantic(
        title=title,
        description=description,
        emoji=Emojis.SUCCESS,
        colour=discord.Colour.brand_green(),
        character="sylv_like",
        footer=footer,
        extra=extra,
    )


def error(
    title: str | None = None,
    description: str | None = None,
    *,
    footer: str | None = None,
    extra: Sequence[str] = (),
) -> Card:
    return _semantic(
        title=title,
        description=description,
        emoji=Emojis.ERROR,
        colour=discord.Colour.brand_red(),
        character="sylv_thinking",
        footer=footer,
        extra=extra,
    )


def warning(
    title: str | None = None,
    description: str | None = None,
    *,
    footer: str | None = None,
    extra: Sequence[str] = (),
) -> Card:
    return _semantic(
        title=title,
        description=description,
        emoji=Emojis.WARNING,
        colour=discord.Colour.yellow(),
        character="sylv_hushed",
        footer=footer,
        extra=extra,
    )


def info(
    title: str | None = None,
    description: str | None = None,
    *,
    footer: str | None = None,
    extra: Sequence[str] = (),
) -> Card:
    return _semantic(
        title=title,
        description=description,
        emoji=None,
        colour=discord.Colour.blue(),
        footer=footer,
        extra=extra,
    )


__all__ = ["error", "info", "success", "warning"]
