from __future__ import annotations

from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

from sylvie import db
from sylvie.ai import prompts
from sylvie.bot.i18n import get_locale
from sylvie.bot.i18n.loc_command import loc_command, loc_group, loc_sub
from sylvie.bot.ui import embeds, modals, views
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

    def _get_agent(self):
        chatbot = self.bot.get_cog("Chatbot")
        if chatbot is None:
            raise AppError("llm_unavailable")
        return chatbot.agent  # ty: ignore[missing-attribute]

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

    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @loc_group(name="settings")
    async def settings(self, _interaction: discord.Interaction) -> None:
        return

    @loc_sub(settings, "birthday")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def settings_birthday(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None

        async with db.session_factory.begin() as session:
            s = await db.get_guild_settings(session, interaction.guild.id)
            enabled = s.birthday_notifications_enabled
            channel_id = s.birthday_channel_id

        channel = interaction.guild.get_channel(channel_id) if channel_id else None
        if not isinstance(channel, discord.TextChannel):
            channel = None

        modal = modals.birthday.BirthdaySettingsModal(
            self.bot, get_locale(interaction), enabled, channel
        )
        await interaction.response.send_modal(modal)

    @loc_group("ai", parent=settings)
    async def settings_ai(self, _interaction: discord.Interaction) -> None:
        return

    @loc_sub(settings_ai, "model")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def settings_ai_model(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_modal(
            modals.chatbot.AISettingsModal(
                self.bot, self._get_agent(), get_locale(interaction)
            )
        )

    @loc_sub(settings_ai, "customize")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def settings_ai_customize(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None

        async with db.session_factory() as session:
            settings = await db.get_guild_settings(session, interaction.guild.id)
            overrides = dict(settings.ai_prompt_overrides or {})

        await interaction.response.send_modal(
            modals.chatbot.PromptCustomizationModal(
                self.bot,
                self._get_agent(),
                get_locale(interaction),
                prompts.effective_values(overrides),
            )
        )

    @loc_sub(settings_ai, "reset")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def settings_ai_reset(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None

        async with db.session_factory.begin() as session:
            settings = await db.get_guild_settings(session, interaction.guild.id)
            settings.ai_provider = None
            settings.ai_model = None
            settings.ai_api_key = None

        self._get_agent().reset_guild(interaction.guild.id)

        locale = get_locale(interaction)
        await interaction.response.send_message(
            embed=embeds.success(
                description=self.bot.t("commands.settings.ai.reset.desc", locale),
            ),
            ephemeral=True,
        )

    @loc_sub(settings_ai, "access")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def settings_ai_access(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None

        async with db.session_factory.begin() as session:
            s = await db.get_guild_settings(session, interaction.guild.id)
            channel_ids, role_ids = list(s.ai_channel_ids), list(s.ai_role_ids)

        locale = get_locale(interaction)
        await interaction.response.send_message(
            embed=embeds.info(
                self.bot.t("commands.settings.ai.access.title", locale),
                self.bot.t("commands.settings.ai.access.desc", locale),
            ),
            view=views.chatbot.AIAccessView(
                self.bot, interaction.user.id, channel_ids, role_ids, locale
            ),
            ephemeral=True,
        )


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(Moderation(bot))
