from __future__ import annotations

from typing import Self

import discord


class Card(discord.ui.Container):
    """A Components V2 container with fluent helpers for common layouts."""

    def __init__(
        self,
        *,
        accent: discord.Colour | int | None = None,
        spoiler: bool = False,
    ) -> None:
        super().__init__(accent_color=accent, spoiler=spoiler)

    def header(
        self,
        emoji: str | None,
        title: str,
        *,
        thumbnail: str | None = None,
    ) -> Self:
        text = f"## {emoji} {title}" if emoji else f"## {title}"
        display = discord.ui.TextDisplay(text)
        if thumbnail:
            self.add_item(
                discord.ui.Section(
                    display,
                    accessory=discord.ui.Thumbnail(thumbnail),
                )
            )
        else:
            self.add_item(display)
        return self

    def text(self, content: str) -> Self:
        self.add_item(discord.ui.TextDisplay(content))
        return self

    def footer(self, content: str) -> Self:
        self.add_item(discord.ui.TextDisplay(f"-# {content}"))
        return self

    def divider(self, *, large: bool = False) -> Self:
        spacing = (
            discord.SeparatorSpacing.large if large else discord.SeparatorSpacing.small
        )
        self.add_item(discord.ui.Separator(spacing=spacing))
        return self

    def media(
        self,
        url: str,
        *,
        description: str | None = None,
        spoiler: bool = False,
    ) -> Self:
        item = discord.MediaGalleryItem(
            url,
            description=description,
            spoiler=spoiler,
        )
        self.add_item(discord.ui.MediaGallery(item))
        return self

    def actions(self, *items: discord.ui.Item[discord.ui.LayoutView]) -> Self:
        self.add_item(discord.ui.ActionRow(*items))
        return self
