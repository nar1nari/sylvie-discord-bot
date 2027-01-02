from __future__ import annotations

import time
from typing import TYPE_CHECKING

import discord
from discord.ext import commands

from sylvie.bot.i18n import get_locale
from sylvie.bot.i18n.loc_command import loc_command
from sylvie.bot.ui import components, views
from sylvie.bot.ui.views.base import CardView

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


class Information(commands.Cog):
    def __init__(self, bot: Sylvie) -> None:
        self.bot = bot
        self._command_ids: dict[str, int] = {}

    async def _get_command_ids(self) -> dict[str, int]:
        if not self._command_ids:
            try:
                fetched = await self.bot.tree.fetch_commands()
            except discord.HTTPException:
                return {}
            self._command_ids = {
                c.name: c.id
                for c in fetched
                if c.type is discord.AppCommandType.chat_input
            }
        return self._command_ids

    @loc_command()
    async def ping(self, interaction: discord.Interaction) -> None:
        locale = get_locale(interaction)

        start = time.perf_counter()
        card = components.warning(
            title=self.bot.t("commands.ping.pinging_title", locale),
            description=self.bot.t("commands.ping.pinging_desc", locale),
        )
        await interaction.response.send_message(view=CardView(card), ephemeral=True)
        rest_ms = (time.perf_counter() - start) * 1000

        ws_ms = self.bot.latency * 1000

        card = components.success(
            title=self.bot.t("commands.ping.title", locale),
            description=(
                f"**WebSocket** `{ws_ms:.1f} ms`\n**REST**      `{rest_ms:.1f} ms`"
            ),
        )
        await interaction.edit_original_response(view=CardView(card))

    @loc_command()
    async def help(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        locale = get_locale(interaction)

        categories = await components.help.collect_categories(
            self.bot, locale, await self._get_command_ids()
        )
        view = views.help.HelpView(self.bot, interaction.user.id, locale, categories)
        await view.send(interaction, ephemeral=True)


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(Information(bot))
