from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui.components.card import Card

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


class BaseView(discord.ui.LayoutView):
    def __init__(
        self,
        bot: Sylvie | None = None,
        author_id: int | None = None,
        *,
        timeout: float | None = 180.0,
    ) -> None:
        super().__init__(timeout=timeout)
        self.bot = bot
        self.author_id = author_id
        self.message: discord.Message | discord.WebhookMessage | None = None

    async def send(
        self,
        interaction: discord.Interaction,
        *,
        ephemeral: bool = False,
    ) -> discord.Message | discord.WebhookMessage:
        if interaction.response.is_done():
            self.message = await interaction.followup.send(
                view=self,
                ephemeral=ephemeral,
                wait=True,
            )
        else:
            await interaction.response.send_message(
                view=self,
                ephemeral=ephemeral,
            )
            self.message = await interaction.original_response()
        return self.message

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return self.author_id is None or interaction.user.id == self.author_id

    def disable_components(self) -> None:
        interactive = (
            discord.ui.Button,
            discord.ui.Select,
            discord.ui.ChannelSelect,
            discord.ui.RoleSelect,
            discord.ui.UserSelect,
            discord.ui.MentionableSelect,
        )
        for item in self.walk_children():
            if isinstance(item, interactive):
                item.disabled = True

    async def on_timeout(self) -> None:
        self.disable_components()
        if self.message is not None:
            with contextlib.suppress(discord.HTTPException):
                await self.message.edit(view=self)


class CardView(BaseView):
    def __init__(
        self,
        card: Card,
        *,
        bot: Sylvie | None = None,
        author_id: int | None = None,
        timeout: float | None = None,
    ) -> None:
        super().__init__(bot, author_id, timeout=timeout)
        self.card = card
        self.add_item(card)


async def send_card(
    interaction: discord.Interaction,
    card: Card,
    *,
    ephemeral: bool = False,
) -> discord.Message | discord.WebhookMessage:
    return await CardView(card).send(interaction, ephemeral=ephemeral)
