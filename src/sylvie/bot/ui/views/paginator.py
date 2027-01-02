from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui.components.card import Card
from sylvie.bot.ui.components.pages import Pages
from sylvie.bot.ui.emojis import Emojis
from sylvie.bot.ui.views.base import BaseView, CardView

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


class PaginatedView(BaseView):
    def __init__(
        self,
        bot: Sylvie | None,
        pages: Pages | Sequence[Card],
        *,
        author_id: int | None = None,
        timeout: float = 180.0,
        start: int = 0,
    ) -> None:
        super().__init__(bot, author_id, timeout=timeout)
        self.pages = pages if isinstance(pages, Pages) else Pages.from_cards(pages)
        self.current = max(0, min(start, len(self.pages) - 1))
        self._render()

    def _render(self) -> None:
        self.clear_items()
        self.add_item(self.pages.render(self.current))
        self.add_item(self._nav_row())

    def _nav_row(self) -> discord.ui.ActionRow:
        at_start = self.current == 0
        at_end = self.current == len(self.pages) - 1

        first = discord.ui.Button(
            emoji=Emojis.REWIND,
            style=discord.ButtonStyle.grey,
            disabled=at_start,
        )
        prev = discord.ui.Button(
            emoji=Emojis.REVERSE,
            style=discord.ButtonStyle.grey,
            disabled=at_start,
        )
        counter = discord.ui.Button(
            label=f"{self.current + 1}/{len(self.pages)}",
            style=discord.ButtonStyle.grey,
            disabled=True,
        )
        nxt = discord.ui.Button(
            emoji=Emojis.PLAY,
            style=discord.ButtonStyle.grey,
            disabled=at_end,
        )
        last = discord.ui.Button(
            emoji=Emojis.FORWARD,
            style=discord.ButtonStyle.grey,
            disabled=at_end,
        )

        first.callback = self._first_page
        prev.callback = self._prev_page
        nxt.callback = self._next_page
        last.callback = self._last_page

        return discord.ui.ActionRow(first, prev, counter, nxt, last)

    async def _go_to(self, interaction: discord.Interaction, index: int) -> None:
        if not 0 <= index < len(self.pages) or index == self.current:
            return
        self.current = index
        self._render()
        await interaction.response.edit_message(view=self)

    async def _first_page(self, interaction: discord.Interaction) -> None:
        await self._go_to(interaction, 0)

    async def _prev_page(self, interaction: discord.Interaction) -> None:
        await self._go_to(interaction, self.current - 1)

    async def _next_page(self, interaction: discord.Interaction) -> None:
        await self._go_to(interaction, self.current + 1)

    async def _last_page(self, interaction: discord.Interaction) -> None:
        await self._go_to(interaction, len(self.pages) - 1)


async def send_pages(
    interaction: discord.Interaction,
    pages: Pages | Sequence[Card],
    *,
    bot: Sylvie | None = None,
    author_id: int | None = None,
    ephemeral: bool = False,
    timeout: float = 180.0,
) -> discord.Message | discord.WebhookMessage:
    source = pages if isinstance(pages, Pages) else Pages.from_cards(pages)
    if len(source) == 1:
        view: BaseView = CardView(
            source.render(0),
            bot=bot,
            author_id=author_id,
        )
    else:
        view = PaginatedView(
            bot,
            source,
            author_id=author_id,
            timeout=timeout,
        )
    return await view.send(interaction, ephemeral=ephemeral)
