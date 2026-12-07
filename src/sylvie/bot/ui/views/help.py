from __future__ import annotations

from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui.embeds.help import (
    HelpCategory,
    HelpCommand,
    category_embed,
    command_embed,
    main_embed,
    page_commands,
    page_count,
)
from sylvie.bot.ui.views.owned import OwnedView

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


class HelpView(OwnedView):
    def __init__(
        self,
        bot: Sylvie,
        author_id: int,
        locale: str,
        categories: list[HelpCategory],
    ) -> None:
        super().__init__(bot, author_id)
        self.bot, self.locale, self.categories = bot, locale, categories

    def show_main(self) -> discord.Embed:
        self.clear_items()
        select = discord.ui.Select(
            placeholder=self.bot.t("commands.help.select_category", self.locale),
            options=[
                discord.SelectOption(label=c.name, value=str(i), emoji=c.emoji)
                for i, c in enumerate(self.categories[:25])
            ],
        )

        async def on_select(interaction: discord.Interaction) -> None:
            category = self.categories[int(select.values[0])]
            await self._update(interaction, self.show_category(category, 0))

        select.callback = on_select
        self.add_item(select)
        return main_embed(self.bot, self.categories, self.locale)

    def show_category(self, category: HelpCategory, page: int) -> discord.Embed:
        self.clear_items()
        entries = page_commands(category, page)
        select = discord.ui.Select(
            placeholder=self.bot.t("commands.help.select_command", self.locale),
            options=[
                discord.SelectOption(
                    label=c.name,
                    value=str(i),
                    description=c.description[:100],
                )
                for i, c in enumerate(entries)
            ],
            row=0,
        )

        async def on_select(interaction: discord.Interaction) -> None:
            command = entries[int(select.values[0])]
            embed = self.show_command(category, command, page)
            await self._update(interaction, embed)

        select.callback = on_select
        self.add_item(select)

        total_pages = page_count(category)
        if total_pages > 1:
            self._add_button(
                lambda: self.show_category(category, page - 1),
                emoji="◀️",
                disabled=page == 0,
            )
        self._add_button(
            self.show_main,
            label="← " + self.bot.t("commands.help.all_categories", self.locale),
            style=discord.ButtonStyle.danger,
        )
        if total_pages > 1:
            self._add_button(
                lambda: self.show_category(category, page + 1),
                emoji="▶️",
                disabled=page >= total_pages - 1,
            )
        return category_embed(self.bot, category, self.locale, page)

    def show_command(
        self, category: HelpCategory, command: HelpCommand, page: int
    ) -> discord.Embed:
        self.clear_items()
        self._add_button(
            lambda: self.show_category(category, page),
            label=f"← {category.name}",
            emoji=category.emoji,
        )
        return command_embed(self.bot, command, self.locale)

    def _add_button(self, show, **kwargs) -> None:
        button = discord.ui.Button(row=1, **kwargs)

        async def callback(interaction: discord.Interaction) -> None:
            await self._update(interaction, show())

        button.callback = callback
        self.add_item(button)

    async def _update(
        self, interaction: discord.Interaction, embed: discord.Embed
    ) -> None:
        await interaction.response.edit_message(embed=embed, view=self)
