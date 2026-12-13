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

    def can_moderate_user(self, author: discord.Member, target: discord.Member) -> bool:
        guild = author.guild

        if target == author:
            raise AppError("mod_self")
        if target.id == guild.owner_id:
            raise AppError("mod_owner")
        if target == guild.me:
            raise AppError("mod_me")
        if author.id != guild.owner_id and target.top_role >= author.top_role:
            raise AppError("mod_role_greater")
        return True

    def format_reason(
        self, reason: str | None, author: discord.Member | discord.User
    ) -> str:
        text = f"{reason or '-'} (by: {author.display_name})"
        return text[:512]

    @loc_command()
    @app_commands.checks.bot_has_permissions(
        manage_messages=True, read_message_history=True
    )
    @app_commands.default_permissions(manage_messages=True)
    async def clear(
        self,
        interaction: discord.Interaction,
        amount: app_commands.Range[int, 1, 100],
        *,
        reason: str | None,
    ) -> None:
        await interaction.response.defer(ephemeral=True)

        if not isinstance(interaction.channel, PURGEABLE_CHANNELS):
            raise AppError("clear_unsupported_channel")
        deleted = await interaction.channel.purge(
            limit=amount, reason=self.format_reason(reason, interaction.user)
        )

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

    @loc_command()
    @app_commands.checks.has_permissions(kick_members=True)
    @app_commands.checks.bot_has_permissions(kick_members=True)
    @app_commands.default_permissions(kick_members=True)
    @app_commands.guild_only()
    async def kick(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        *,
        reason: str | None,
    ) -> None:
        assert isinstance(interaction.user, discord.Member)
        locale = get_locale(interaction)
        if self.can_moderate_user(interaction.user, member):
            await member.kick(reason=self.format_reason(reason, interaction.user))
            await interaction.response.send_message(
                embed=embeds.success(
                    title=self.bot.t("commands.kick.title", locale),
                    description=self.bot.t(
                        f"commands.kick.desc_{'reason' if reason else 'no_reason'}",
                        locale=locale,
                        member=member.mention,
                        reason=reason,
                    ),
                )
            )


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(Moderation(bot))
