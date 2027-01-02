from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

import discord

from sylvie.bot.ui.components.help import (
    HelpCategory,
    HelpCommand,
    category_card,
    command_card,
    main_card,
    page_commands,
    page_count,
)
from sylvie.bot.ui.views.base import BaseView

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


class HelpView(BaseView):
    def __init__(
        self,
        bot: Sylvie,
        author_id: int,
        locale: str,
        categories: list[HelpCategory],
    ) -> None:
        super().__init__(bot, author_id)
        self.bot: Sylvie = bot
        self.locale = locale
        self.categories = categories
        self.show_main()

    def show_main(self) -> None:
        self.clear_items()
        card = main_card(self.bot, self.categories, self.locale)
        select = discord.ui.Select(
            placeholder=self.bot.t("commands.help.select_category", self.locale),
            options=[
                discord.SelectOption(label=c.name, value=str(i), emoji=c.emoji)
                for i, c in enumerate(self.categories[:25])
            ],
        )

        async def on_select(interaction: discord.Interaction) -> None:
            category = self.categories[int(select.values[0])]
            self.show_category(category, 0)
            await self._update(interaction)

        select.callback = on_select
        card.actions(select)
        self.add_item(card)

    def show_category(self, category: HelpCategory, page: int) -> None:
        self.clear_items()
        entries = page_commands(category, page)
        card = category_card(self.bot, category, self.locale, page)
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
        )

        async def on_select(interaction: discord.Interaction) -> None:
            command = entries[int(select.values[0])]
            self.show_command(category, command, page)
            await self._update(interaction)

        select.callback = on_select
        card.actions(select)

        total_pages = page_count(category)
        buttons: list[discord.ui.Button] = []
        if total_pages > 1:
            buttons.append(
                self._button(
                    lambda: self.show_category(category, page - 1),
                    emoji="◀️",
                    disabled=page == 0,
                )
            )
        buttons.append(
            self._button(
                self.show_main,
                label="← " + self.bot.t("commands.help.all_categories", self.locale),
                style=discord.ButtonStyle.danger,
            )
        )
        if total_pages > 1:
            buttons.append(
                self._button(
                    lambda: self.show_category(category, page + 1),
                    emoji="▶️",
                    disabled=page >= total_pages - 1,
                )
            )
        card.actions(*buttons)
        self.add_item(card)

    def show_command(
        self, category: HelpCategory, command: HelpCommand, page: int
    ) -> None:
        self.clear_items()
        card = command_card(self.bot, command, self.locale)
        card.actions(
            self._button(
                lambda: self.show_category(category, page),
                label=f"← {category.name}",
                emoji=category.emoji,
            )
        )
        self.add_item(card)

    def _button(self, show: Callable[[], None], **kwargs: Any) -> discord.ui.Button:
        button = discord.ui.Button(**kwargs)

        async def callback(interaction: discord.Interaction) -> None:
            show()
            await self._update(interaction)

        button.callback = callback
        return button

    async def _update(self, interaction: discord.Interaction) -> None:
        await interaction.response.edit_message(view=self)
