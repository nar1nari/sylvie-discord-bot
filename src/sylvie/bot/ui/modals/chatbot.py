from __future__ import annotations

from typing import TYPE_CHECKING

import discord

from sylvie import db
from sylvie.ai import prompts
from sylvie.ai.agent import Agent
from sylvie.ai.client import AIError, chat_completion, check_capabilities
from sylvie.ai.providers import PROVIDERS, AIConfig
from sylvie.bot.ui import components
from sylvie.bot.ui.views.base import send_card
from sylvie.exceptions import AppError

from .base import BaseModal

if TYPE_CHECKING:
    from bot import Sylvie


class AISettingsModal(BaseModal):
    def __init__(self, bot: Sylvie, agent: Agent, locale: str) -> None:
        super().__init__(title=bot.t("commands.settings.ai.model.title", locale))
        self.bot = bot
        self.agent = agent
        self.locale = locale

        self.provider = discord.ui.Select(
            options=[
                discord.SelectOption(label=p.label, value=p.key)
                for p in PROVIDERS.values()
            ]
        )
        self.model = discord.ui.TextInput(
            required=False,
            placeholder=bot.t("commands.settings.ai.model.placeholder", locale),
        )
        self.api_key = discord.ui.TextInput(placeholder="API key")

        self.add_item(
            discord.ui.Label(
                text=bot.t("commands.settings.ai.model.provider", locale),
                component=self.provider,
            )
        )
        self.add_item(
            discord.ui.Label(
                text=bot.t("commands.settings.ai.model.model", locale),
                description=bot.t("commands.settings.ai.model.model_hint", locale),
                component=self.model,
            )
        )
        self.add_item(
            discord.ui.Label(
                text=bot.t("commands.settings.ai.model.api_key", locale),
                component=self.api_key,
            )
        )

    async def on_submit(self, interaction: discord.Interaction) -> None:
        assert interaction.guild_id is not None
        await interaction.response.defer(ephemeral=True)

        provider = self.provider.values[0]
        model = self.model.value.strip() or PROVIDERS[provider].default_model
        config = AIConfig(provider, model, self.api_key.value.strip())

        try:
            await chat_completion(
                config,
                [{"role": "user", "content": "ping"}],
                max_tokens=16,
            )
            check_capabilities(config, images=False, pdf=False, tools=True)
        except AIError as e:
            raise AppError(e.code)

        async with db.session_factory.begin() as session:
            settings = await db.get_guild_settings(session, interaction.guild_id)
            settings.ai_provider = provider
            settings.ai_model = model
            settings.ai_api_key = config.api_key

        self.agent.reset_guild(interaction.guild_id)

        await send_card(
            interaction,
            components.settings.ai_model_saved_card(
                self.bot,
                PROVIDERS[provider].label,
                model,
                self.locale,
            ),
            ephemeral=True,
        )


class PromptCustomizationModal(BaseModal):
    def __init__(
        self, bot: Sylvie, agent: Agent, locale: str, values: dict[str, str]
    ) -> None:
        super().__init__(title=bot.t("commands.settings.ai.customize.title", locale))
        self.bot = bot
        self.agent = agent
        self.locale = locale
        self.inputs: dict[str, discord.ui.TextInput] = {}

        placeholder = bot.t("commands.settings.ai.customize.placeholder", locale)
        for name in prompts.CUSTOMIZABLE_BLOCKS:
            field = discord.ui.TextInput(
                style=discord.TextStyle.paragraph,
                required=False,
                max_length=4000,
                default=values.get(name, ""),
                placeholder=placeholder,
            )
            self.inputs[name] = field
            self.add_item(
                discord.ui.Label(
                    text=bot.t(f"commands.settings.ai.customize.blocks.{name}", locale),
                    description=bot.t("commands.settings.ai.customize.hint", locale),
                    component=field,
                )
            )

    async def on_submit(self, interaction: discord.Interaction) -> None:
        assert interaction.guild_id is not None
        await interaction.response.defer(ephemeral=True)

        overrides = prompts.compute_overrides(
            {name: field.value for name, field in self.inputs.items()}
        )

        async with db.session_factory.begin() as session:
            settings = await db.get_guild_settings(session, interaction.guild_id)
            settings.ai_prompt_overrides = overrides

        self.agent.reset_guild(interaction.guild_id)

        await send_card(
            interaction,
            components.settings.ai_customize_saved_card(
                self.bot,
                list(overrides),
                len(prompts.CUSTOMIZABLE_BLOCKS),
                self.locale,
            ),
            ephemeral=True,
        )
