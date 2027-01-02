from __future__ import annotations

import discord

from .card import Card


def media_card(
    image_url: str,
    *,
    title: str | None = None,
    emoji: str | None = None,
    description: str | None = None,
    footer: str | None = None,
    thumbnail: str | None = None,
    link_label: str | None = None,
    link_url: str | None = None,
    accent: discord.Colour | None = None,
) -> Card:
    card = Card(accent=accent or discord.Colour.blue())

    if title:
        card.header(emoji, title, thumbnail=thumbnail)
        if description:
            card.divider()
            card.text(description)
    elif description:
        card.text(description)

    if title or description:
        card.divider()

    card.media(image_url, description=title or description)

    if footer:
        card.divider()
        card.footer(footer)

    if link_url and link_label:
        card.actions(
            discord.ui.Button(
                label=link_label,
                url=link_url,
                style=discord.ButtonStyle.link,
            )
        )

    return card
