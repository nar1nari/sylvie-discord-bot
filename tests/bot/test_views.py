from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock

import discord
from discord.ui.select import BaseSelect

from sylvie.bot.ui import components
from sylvie.bot.ui.views.base import CardView
from sylvie.bot.ui.views.chatbot import AIAccessView
from sylvie.bot.ui.views.help import HelpView
from sylvie.bot.ui.views.paginator import PaginatedView


def _help_command(name: str = "/ping") -> components.help.HelpCommand:
    return components.help.HelpCommand(
        name=name,
        mention=f"`{name}`",
        description="Description",
        params=[],
        nsfw=False,
        guild_only=False,
        permissions=None,
    )


def _help_category() -> components.help.HelpCategory:
    return components.help.HelpCategory(
        name="Info",
        emoji="i",
        emoji_key="info",
        commands=[_help_command()],
    )


def _buttons(view: discord.ui.LayoutView) -> list[discord.ui.Button]:
    return [
        item for item in view.walk_children() if isinstance(item, discord.ui.Button)
    ]


_SELECT_TYPES = (
    discord.ui.Select,
    discord.ui.ChannelSelect,
    discord.ui.RoleSelect,
    discord.ui.UserSelect,
    discord.ui.MentionableSelect,
)


def _selects(view: discord.ui.LayoutView) -> list[BaseSelect]:
    return [item for item in view.walk_children() if isinstance(item, _SELECT_TYPES)]


def test_help_view_navigation_and_callbacks(fake_bot) -> None:
    view = HelpView(fake_bot, 42, "en", [_help_category()])

    view.to_components()
    selects = _selects(view)
    assert len(selects) == 1
    assert selects[0].view is view

    category = view.categories[0]
    view.show_category(category, 0)
    view.to_components()
    assert len(_selects(view)) == 1
    assert all(button.view is view for button in _buttons(view))

    view.show_command(category, category.commands[0], 0)
    view.to_components()
    back = _buttons(view)
    assert len(back) == 1
    assert back[0].view is view

    view.show_main()
    view.to_components()
    assert len(_selects(view)) == 1


def test_paginated_view_navigation() -> None:
    pages = components.Pages(
        3, lambda index: components.info(description=f"page {index}")
    )
    view = PaginatedView(None, pages, author_id=1)

    assert view.current == 0
    buttons = _buttons(view)
    assert buttons[2].label == "1/3"
    assert buttons[0].disabled and buttons[1].disabled
    assert not buttons[3].disabled and not buttons[4].disabled

    edit_message = AsyncMock()
    interaction = cast(
        "discord.Interaction",
        SimpleNamespace(response=SimpleNamespace(edit_message=edit_message)),
    )

    async def run() -> None:
        await view._next_page(interaction)
        assert view.current == 1

        await view._last_page(interaction)
        assert view.current == 2

        await view._next_page(interaction)
        await view._go_to(interaction, 2)
        assert view.current == 2

        await view._prev_page(interaction)
        assert view.current == 1

        await view._first_page(interaction)
        assert view.current == 0

    asyncio.run(run())
    assert edit_message.await_count == 4


def test_paginated_view_interaction_check() -> None:
    pages = components.Pages(1, lambda _: components.info(description="p"))
    view = PaginatedView(None, pages, author_id=7)
    owner = cast("discord.Interaction", SimpleNamespace(user=SimpleNamespace(id=7)))
    other = cast("discord.Interaction", SimpleNamespace(user=SimpleNamespace(id=8)))

    assert asyncio.run(view.interaction_check(owner))
    assert not asyncio.run(view.interaction_check(other))


def test_paginated_view_disable_components() -> None:
    pages = components.Pages(
        2, lambda index: components.info(description=f"page {index}")
    )
    view = PaginatedView(None, pages)

    view.disable_components()

    assert all(button.disabled for button in _buttons(view))


async def test_paginated_view_timeout_edits_message() -> None:
    pages = components.Pages(
        2, lambda index: components.info(description=f"page {index}")
    )
    view = PaginatedView(None, pages)
    edit = AsyncMock()
    view.message = cast("discord.Message", SimpleNamespace(edit=edit))

    await view.on_timeout()

    assert all(button.disabled for button in _buttons(view))
    edit.assert_awaited_once_with(view=view)


def test_ai_access_view_controls(fake_bot) -> None:
    view = AIAccessView(
        fake_bot,
        1,
        [10],
        [20],
        "en",
    )
    view.to_components()

    selects = _selects(view)
    assert len(selects) == 2
    assert all(select.view is view for select in selects)
    assert selects[0].default_values[0].id == 10  # ty: ignore[missing-attribute]
    assert selects[1].default_values[0].id == 20  # ty: ignore[missing-attribute]

    view.disable_components()
    assert all(select.disabled for select in selects)


def test_pages_single_is_card_view() -> None:
    card = components.info(description="single")
    view = CardView(card)
    assert view.to_components()[0]["type"] == discord.ComponentType.container.value
