from __future__ import annotations

from typing import TYPE_CHECKING

import discord

from sylvie import db
from sylvie.bot.ui import components
from sylvie.bot.ui.views.base import send_card

from .base import BaseModal

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


class BirthdaySettingsModal(BaseModal):
    def __init__(
        self,
        bot: Sylvie,
        locale: str,
        enabled: bool,
        channel: discord.TextChannel | None,
    ) -> None:
        super().__init__(
            title=bot.t("commands.settings.birthday.title", locale=locale),
            timeout=300,
        )
        self.bot = bot
        self.locale = locale

        self.enabled_select = discord.ui.Select(
            options=[
                discord.SelectOption(
                    label=bot.t("commands.settings.birthday.on", locale=locale),
                    value="on",
                    default=enabled,
                ),
                discord.SelectOption(
                    label=bot.t("commands.settings.birthday.off", locale=locale),
                    value="off",
                    default=not enabled,
                ),
            ],
        )

        self.channel_select = discord.ui.ChannelSelect(
            channel_types=[discord.ChannelType.text, discord.ChannelType.news],
            default_values=[channel] if channel else discord.utils.MISSING,
            min_values=0,
            max_values=1,
            required=False,
        )

        self.add_item(
            discord.ui.Label(
                text=bot.t("commands.settings.birthday.enabled_label", locale=locale),
                component=self.enabled_select,
            )
        )
        self.add_item(
            discord.ui.Label(
                text=bot.t("commands.settings.birthday.channel_label", locale=locale),
                description=bot.t(
                    "commands.settings.birthday.channel_hint", locale=locale
                ),
                component=self.channel_select,
            )
        )

    async def on_submit(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None

        enabled = self.enabled_select.values[0] == "on"
        channel_id = (
            self.channel_select.values[0].id if self.channel_select.values else None
        )

        async with db.session_factory.begin() as session:
            settings = await db.get_guild_settings(session, interaction.guild.id)
            settings.birthday_notifications_enabled = enabled
            settings.birthday_channel_id = channel_id

        await send_card(
            interaction,
            components.settings.birthday_saved_card(
                self.bot,
                enabled,
                channel_id,
                self.locale,
            ),
            ephemeral=True,
        )
