from __future__ import annotations

import random
from typing import TYPE_CHECKING

import discord
from discord.ext import commands

from sylvie.bot.i18n import get_locale
from sylvie.bot.i18n.loc_command import loc_group, loc_sub
from sylvie.bot.ui import components
from sylvie.bot.ui.emojis import Emojis
from sylvie.bot.ui.views.base import send_card
from sylvie.exceptions import AppError
from sylvie.services.gifs import ROLEPLAY_ACTIONS, GifClient, RoleplayAction

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


class Roleplay(commands.Cog):
    def __init__(self, bot: Sylvie) -> None:
        self.bot = bot
        self.gifs = GifClient(bot.http_client, bot.config.api_base_url)

    async def _gifs(self, action: RoleplayAction) -> list[str]:
        return await self.gifs.list_gifs(action.name)

    def _message(
        self,
        action: RoleplayAction,
        locale: str,
        author: str,
        target: str | None,
    ) -> str:
        suffix = (
            f"{action.name}.msg_target" if target else f"{action.name}.msg_no_target"
        )
        return self.bot.t(
            f"commands.rp.{suffix}",
            locale=locale,
            author=author,
            target=target,
        )

    async def run_action(
        self,
        interaction: discord.Interaction,
        action: RoleplayAction,
        target: discord.User | discord.Member | None,
    ) -> None:
        locale = get_locale(interaction)
        author = interaction.user

        if target is None:
            target = author

        is_self = target == author
        if action.needs_target and is_self:
            raise AppError("rp_need_target")

        gifs = await self._gifs(action)
        if not gifs:
            raise AppError("fetch_fail")

        gif = random.choice(gifs)
        msg = self._message(
            action,
            locale,
            author=author.mention,
            target=None if is_self else target.mention,
        )

        card = components.media.media_card(
            gif,
            title=msg,
            emoji=Emojis.MASKS,
        )
        await send_card(interaction, card)

    @loc_group("rp")
    async def rp(self, _interaction: discord.Interaction) -> None:
        return

    @loc_sub(rp, "hug", param_keys={"target": "commands.rp.params.target"})
    async def rp_hug(
        self, interaction: discord.Interaction, target: discord.User
    ) -> None:
        await interaction.response.defer()
        await self.run_action(interaction, ROLEPLAY_ACTIONS["hug"], target)

    @loc_sub(rp, "kiss", param_keys={"target": "commands.rp.params.target"})
    async def rp_kiss(
        self, interaction: discord.Interaction, target: discord.User
    ) -> None:
        await interaction.response.defer()
        await self.run_action(interaction, ROLEPLAY_ACTIONS["kiss"], target)

    @loc_sub(rp, "bite", param_keys={"target": "commands.rp.params.target"})
    async def rp_bite(
        self, interaction: discord.Interaction, target: discord.User
    ) -> None:
        await interaction.response.defer()
        await self.run_action(interaction, ROLEPLAY_ACTIONS["bite"], target)

    @loc_sub(rp, "lick", param_keys={"target": "commands.rp.params.target"})
    async def rp_lick(
        self, interaction: discord.Interaction, target: discord.User
    ) -> None:
        await interaction.response.defer()
        await self.run_action(interaction, ROLEPLAY_ACTIONS["lick"], target)

    @loc_sub(rp, "pat", param_keys={"target": "commands.rp.params.target"})
    async def rp_pat(
        self, interaction: discord.Interaction, target: discord.User
    ) -> None:
        await interaction.response.defer()
        await self.run_action(interaction, ROLEPLAY_ACTIONS["pat"], target)

    @loc_sub(rp, "sleep", param_keys={"target": "commands.rp.params.target"})
    async def rp_sleep(
        self, interaction: discord.Interaction, target: discord.User | None = None
    ) -> None:
        await interaction.response.defer()
        await self.run_action(interaction, ROLEPLAY_ACTIONS["sleep"], target)


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(Roleplay(bot))
