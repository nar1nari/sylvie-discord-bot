from __future__ import annotations

from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui.emojis import Emojis
from sylvie.bot.ui.views.owned import OwnedView

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


class PaginatorView(OwnedView):
    def __init__(
        self,
        bot: Sylvie,
        pages: list[discord.Embed],
        *,
        author_id: int | None = None,
        timeout: float = 180.0,
    ) -> None:
        super().__init__(bot, author_id, timeout=timeout)
        self.pages = pages
        self.current = 0
        self._update_buttons()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return self.author_id is None or interaction.user.id == self.author_id

    def _update_buttons(self) -> None:
        self.first_page.disabled = self.current == 0
        self.prev_page.disabled = self.current == 0
        self.next_page.disabled = self.current == len(self.pages) - 1
        self.last_page.disabled = self.current == len(self.pages) - 1
        self.page_counter.label = f"{self.current + 1}/{len(self.pages)}"

    async def _go_to(self, interaction: discord.Interaction, index: int) -> None:
        self.current = index
        self._update_buttons()
        await interaction.response.edit_message(
            embed=self.pages[self.current], view=self
        )

    @discord.ui.button(emoji=Emojis.REWIND, style=discord.ButtonStyle.grey)
    async def first_page(self, interaction: discord.Interaction, _: discord.ui.Button):
        await self._go_to(interaction, 0)

    @discord.ui.button(emoji=Emojis.REVERSE, style=discord.ButtonStyle.grey)
    async def prev_page(self, interaction: discord.Interaction, _: discord.ui.Button):
        await self._go_to(interaction, self.current - 1)

    @discord.ui.button(label="1/1", style=discord.ButtonStyle.grey, disabled=True)
    async def page_counter(
        self, interaction: discord.Interaction, _: discord.ui.Button
    ):
        pass

    @discord.ui.button(emoji=Emojis.PLAY, style=discord.ButtonStyle.grey)
    async def next_page(self, interaction: discord.Interaction, _: discord.ui.Button):
        await self._go_to(interaction, self.current + 1)

    @discord.ui.button(emoji=Emojis.FORWARD, style=discord.ButtonStyle.grey)
    async def last_page(self, interaction: discord.Interaction, _: discord.ui.Button):
        await self._go_to(interaction, len(self.pages) - 1)
