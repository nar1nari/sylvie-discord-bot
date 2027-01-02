from __future__ import annotations

import discord


def walk(component: discord.ui.Item) -> list[discord.ui.Item]:
    found: list[discord.ui.Item] = []
    stack = [component]
    while stack:
        item = stack.pop()
        found.append(item)
        if hasattr(item, "children"):
            stack.extend(reversed(list(item.children)))  # ty: ignore[invalid-argument-type]
        if isinstance(item, discord.ui.Section) and item.accessory is not None:
            stack.append(item.accessory)
    return found


def texts(card: discord.ui.Item) -> list[str]:
    return [
        item.content for item in walk(card) if isinstance(item, discord.ui.TextDisplay)
    ]


def text(card: discord.ui.Item) -> str:
    return "\n".join(texts(card))


def thumbnails(card: discord.ui.Item) -> list[discord.ui.Thumbnail]:
    return [item for item in walk(card) if isinstance(item, discord.ui.Thumbnail)]


def media_urls(card: discord.ui.Item) -> list[str]:
    return [
        item.media.url
        for item in walk(card)
        if isinstance(item, discord.ui.MediaGallery)
        for item in item.items
    ]
