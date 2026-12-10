from __future__ import annotations

import random
import textwrap
from enum import Enum
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

from sylvie.bot.i18n import get_locale
from sylvie.bot.i18n.loc_command import loc_command
from sylvie.bot.ui import embeds
from sylvie.exceptions import AppError
from sylvie.services.booru import BooruClient

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


class Side(Enum):
    heads = "heads"
    tails = "tails"

    def t(self, bot, locale: str) -> str:
        return bot.t(f"commands.coin.{self.value}", locale=locale)


class Fun(commands.Cog):
    def __init__(self, bot: Sylvie) -> None:
        self.bot = bot

        self._safebooru = BooruClient(
            bot.http_client,
            "https://safebooru.org/index.php",
        )

        self._rule34 = BooruClient(
            bot.http_client,
            "https://api.rule34.xxx/index.php",
            {
                "user_id": bot.config.r34_user_id,
                "api_key": bot.config.r34_api_key,
            },
        )

    async def _send_booru_post(
        self,
        interaction: discord.Interaction,
        client: BooruClient,
        tags: str,
    ) -> None:
        await interaction.response.defer()

        post = await client.random_post(tags)

        if post is None:
            raise AppError("booru_not_found")

        embed = (
            embeds.info()
            .set_image(url=post.file_url)
            .set_footer(
                text=textwrap.shorten(
                    post.tags,
                    2048,
                    placeholder="…",
                )
            )
        )

        view = discord.ui.View()

        if post.source.startswith(("http://", "https://")):
            view.add_item(
                discord.ui.Button(
                    label=self.bot.t(
                        "commands.safebooru.source", get_locale(interaction)
                    ),
                    url=post.source,
                    style=discord.ButtonStyle.link,
                )
            )

        await interaction.followup.send(embed=embed, view=view)

    @loc_command()
    async def cat(self, interaction: discord.Interaction) -> None:
        locale = get_locale(interaction)
        await interaction.response.defer()

        data = await self.bot.http_client.get_json(
            "https://api.thecatapi.com/v1/images/search",
        )

        if not isinstance(data, list) or not data or not isinstance(data[0], dict):
            raise AppError("fetch_fail")

        post = data[0]
        url = post.get("url")

        if not isinstance(url, str) or not url.startswith(("http://", "https://")):
            raise AppError("fetch_fail")

        embed = (
            embeds.info()
            .set_image(url=url)
            .set_footer(
                text=self.bot.t(
                    "commands.cat.footer",
                    id=post.get("id", "?"),
                    width=post.get("width", "?"),
                    height=post.get("height", "?"),
                    locale=locale,
                )
            )
        )

        await interaction.followup.send(embed=embed)

    @loc_command()
    async def dog(self, interaction: discord.Interaction) -> None:
        locale = get_locale(interaction)
        await interaction.response.defer()

        data = await self.bot.http_client.get_json(
            "https://api.thedogapi.com/v1/images/search",
        )

        if not isinstance(data, list) or not data or not isinstance(data[0], dict):
            raise AppError("fetch_fail")

        post = data[0]
        url = post.get("url")

        if not isinstance(url, str) or not url.startswith(("http://", "https://")):
            raise AppError("fetch_fail")

        embed = (
            embeds.info()
            .set_image(url=url)
            .set_footer(
                text=self.bot.t(
                    "commands.dog.footer",
                    id=post.get("id", "?"),
                    width=post.get("width", "?"),
                    height=post.get("height", "?"),
                    locale=locale,
                )
            )
        )

        await interaction.followup.send(embed=embed)

    @loc_command()
    @app_commands.choices(
        side=[
            app_commands.Choice(
                name=app_commands.locale_str("Heads", key="commands.coin.heads"),
                value=Side.heads.value,
            ),
            app_commands.Choice(
                name=app_commands.locale_str("Tails", key="commands.coin.tails"),
                value=Side.tails.value,
            ),
        ]
    )
    async def coin(self, interaction: discord.Interaction, side: Side) -> None:
        locale = get_locale(interaction)

        correct = random.choice(list(Side))

        msg = self.bot.t(
            "commands.coin.msg",
            side=side.t(self.bot, locale),
            correct=correct.t(self.bot, locale),
            locale=locale,
        )
        outcome_key = (
            "commands.coin.right" if side == correct else "commands.coin.wrong"
        )

        if side == correct:
            embed = embeds.success()
        else:
            embed = embeds.error()

        embed.title = self.bot.t(outcome_key, locale)
        embed.description = msg

        await interaction.response.send_message(embed=embed)

    @loc_command()
    async def safebooru(
        self, interaction: discord.Interaction, *, tags: str = ""
    ) -> None:
        await self._send_booru_post(interaction, self._safebooru, tags)

    @loc_command(nsfw=True, param_keys={"tags": "commands.safebooru.params.tags"})
    @commands.is_nsfw()
    async def rule34(self, interaction: discord.Interaction, *, tags: str = "") -> None:
        await self._send_booru_post(interaction, self._rule34, tags)

    @loc_command()
    async def swim(self, interaction: discord.Interaction) -> None:
        locale = get_locale(interaction)
        await interaction.response.send_message(
            f"|{self.bot.t('commands.swim.swim', locale=locale)}| |✅|"
        )


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(Fun(bot))
