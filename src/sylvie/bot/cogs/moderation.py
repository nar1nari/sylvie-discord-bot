from __future__ import annotations

from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

from sylvie.bot.i18n import get_locale
from sylvie.bot.i18n.loc_command import loc_command
from sylvie.bot.ui import embeds
from sylvie.exceptions import AppError

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


PURGEABLE_CHANNELS = (
    discord.TextChannel,
    discord.Thread,
    discord.VoiceChannel,
    discord.StageChannel,
)


class Moderation(commands.Cog):
    def __init__(self, bot: Sylvie) -> None:
        self.bot = bot

    @loc_command()
    @app_commands.checks.bot_has_permissions(
        manage_messages=True, read_message_history=True
    )
    @app_commands.default_permissions(manage_messages=True)
    async def clear(
        self, interaction: discord.Interaction, amount: app_commands.Range[int, 1, 100]
    ) -> None:
        await interaction.response.defer(ephemeral=True)

        if not isinstance(interaction.channel, PURGEABLE_CHANNELS):
            raise AppError("clear_unsupported_channel")
        deleted = await interaction.channel.purge(limit=amount)

        message = await interaction.followup.send(
            embed=embeds.success(
                self.bot.t(
                    "commands.clear.deleted",
                    locale=get_locale(interaction),
                    amount=len(deleted),
                )
            ),
            ephemeral=True,
            wait=True,
        )
        await message.delete(delay=5)


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(Moderation(bot))
