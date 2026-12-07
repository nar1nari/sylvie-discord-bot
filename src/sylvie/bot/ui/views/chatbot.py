from __future__ import annotations

from typing import TYPE_CHECKING

import discord

from sylvie import db

from .owned import OwnedView

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


def _defaults(ids: list[int], kind: discord.SelectDefaultValueType):
    return [discord.SelectDefaultValue(id=i, type=kind) for i in ids]


class AIAccessView(OwnedView):
    def __init__(
        self,
        bot: Sylvie,
        author_id: int,
        channel_ids: list[int],
        role_ids: list[int],
        locale: str,
    ) -> None:
        super().__init__(bot, author_id)
        self.author_id = author_id
        self.channels.default_values = _defaults(
            channel_ids, discord.SelectDefaultValueType.channel
        )
        self.roles.default_values = _defaults(
            role_ids, discord.SelectDefaultValueType.role
        )
        self.locale = locale

        self.channels.placeholder = bot.t(
            "commands.settings.ai.access.channels", locale
        )
        self.channels.default_values = _defaults(
            channel_ids, discord.SelectDefaultValueType.channel
        )
        self.roles.placeholder = bot.t("commands.settings.ai.access.roles", locale)
        self.roles.default_values = _defaults(
            role_ids, discord.SelectDefaultValueType.role
        )

    async def _save(self, interaction: discord.Interaction, field: str, ids: list[int]):
        assert interaction.guild_id is not None
        async with db.session_factory.begin() as session:
            settings = await db.get_guild_settings(session, interaction.guild_id)
            setattr(settings, field, ids)
        await interaction.response.defer()

    @discord.ui.select(
        cls=discord.ui.ChannelSelect,
        channel_types=[discord.ChannelType.text, discord.ChannelType.news],
        min_values=0,
        max_values=25,
    )
    async def channels(
        self, interaction: discord.Interaction, select: discord.ui.ChannelSelect
    ) -> None:
        await self._save(interaction, "ai_channel_ids", [c.id for c in select.values])

    @discord.ui.select(
        cls=discord.ui.RoleSelect,
        min_values=0,
        max_values=25,
    )
    async def roles(
        self, interaction: discord.Interaction, select: discord.ui.RoleSelect
    ) -> None:
        await self._save(interaction, "ai_role_ids", [r.id for r in select.values])
