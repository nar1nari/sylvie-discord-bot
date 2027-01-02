from __future__ import annotations

from typing import TYPE_CHECKING

import discord

from sylvie import db
from sylvie.bot.ui.components.card import Card
from sylvie.bot.ui.emojis import Emojis
from sylvie.bot.ui.views.base import BaseView

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


def _defaults(ids: list[int], kind: discord.SelectDefaultValueType):
    return [discord.SelectDefaultValue(id=i, type=kind) for i in ids]


class AIAccessView(BaseView):
    def __init__(
        self,
        bot: Sylvie,
        author_id: int,
        channel_ids: list[int],
        role_ids: list[int],
        locale: str,
    ) -> None:
        super().__init__(bot, author_id)
        self.locale = locale

        self.channels = discord.ui.ChannelSelect(
            channel_types=[discord.ChannelType.text, discord.ChannelType.news],
            min_values=0,
            max_values=25,
            placeholder=bot.t("commands.settings.ai.access.channels", locale),
            default_values=_defaults(
                channel_ids, discord.SelectDefaultValueType.channel
            ),
        )
        self.roles = discord.ui.RoleSelect(
            min_values=0,
            max_values=25,
            placeholder=bot.t("commands.settings.ai.access.roles", locale),
            default_values=_defaults(role_ids, discord.SelectDefaultValueType.role),
        )
        self.channels.callback = self._on_channels
        self.roles.callback = self._on_roles

        card = Card(accent=discord.Colour.blue())
        card.header(
            Emojis.CHATBOT,
            bot.t("commands.settings.ai.access.title", locale),
        )
        card.divider()
        card.text(bot.t("commands.settings.ai.access.desc", locale))
        card.divider()
        card.actions(self.channels)
        card.actions(self.roles)
        self.add_item(card)

    async def _on_channels(self, interaction: discord.Interaction) -> None:
        await self._save(
            interaction,
            "ai_channel_ids",
            [c.id for c in self.channels.values],
        )

    async def _on_roles(self, interaction: discord.Interaction) -> None:
        await self._save(
            interaction,
            "ai_role_ids",
            [r.id for r in self.roles.values],
        )

    async def _save(
        self, interaction: discord.Interaction, field: str, ids: list[int]
    ) -> None:
        assert interaction.guild_id is not None
        async with db.session_factory.begin() as session:
            settings = await db.get_guild_settings(session, interaction.guild_id)
            setattr(settings, field, ids)
        await interaction.response.defer()
