from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui.emojis import Emojis
from sylvie.db.models import Warn

from .card import Card
from .pages import MAX_DESCRIPTION_LENGTH, Pages, truncate

if TYPE_CHECKING:
    from sylvie.bot import Sylvie

MAX_WARNS_PER_PAGE = 10


def _timestamp(value: datetime) -> int:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)

    return int(value.timestamp())


def warns_pages(
    bot: Sylvie,
    guild: discord.Guild | None,
    user: discord.User | discord.Member,
    entries: Sequence[Warn],
    locale: str | None,
) -> Pages:
    blocks: list[str] = []

    for index, entry in enumerate(
        sorted(entries, key=lambda entry: entry.warn_id), start=1
    ):
        moderator = guild.get_member(entry.moderator_id) if guild else None
        moderator_text = moderator.mention if moderator else f"<@{entry.moderator_id}>"

        if entry.expires_at is not None:
            expires = f"<t:{_timestamp(entry.expires_at)}:R>"
        else:
            expires = bot.t("commands.warns.forever", locale=locale)
        reason = entry.reason or bot.t("commands.moderation.no_reason", locale=locale)

        lines = [
            bot.t(
                "commands.warns.item_title",
                locale=locale,
                index=index,
                id=entry.warn_id,
            ),
            f"{Emojis.AVATAR} "
            + bot.t(
                "commands.warns.by",
                locale=locale,
                moderator=moderator_text,
            ),
            f"{Emojis.INFO} "
            + bot.t(
                "commands.warns.reason",
                locale=locale,
                reason=reason,
            ),
            f"{Emojis.CALENDAR} "
            + bot.t(
                "commands.warns.added",
                locale=locale,
                created=f"<t:{_timestamp(entry.created_at)}:R>",
            ),
            f"{Emojis.HOURGLASS} "
            + bot.t(
                "commands.warns.expires",
                locale=locale,
                expires=expires,
            ),
        ]
        blocks.append("\n".join(lines))

    page_blocks: list[list[str]] = []
    current: list[str] = []
    current_length = 0

    for block in blocks:
        block = truncate(block, MAX_DESCRIPTION_LENGTH)
        extra = len(block) + (2 if current else 0)

        if current and (
            len(current) >= MAX_WARNS_PER_PAGE
            or current_length + extra > MAX_DESCRIPTION_LENGTH
        ):
            page_blocks.append(current)
            current = []
            current_length = 0

        current.append(block)
        current_length += len(block) + (2 if current_length else 0)

    if current:
        page_blocks.append(current)
    if not page_blocks:
        page_blocks.append([])

    title = bot.t(
        "commands.warns.title",
        locale=locale,
        user=user.display_name,
    )

    def build(blocks: list[str]) -> Card:
        card = Card(accent=discord.Colour.blue())
        card.header(
            Emojis.WARNING,
            title,
            thumbnail=user.display_avatar.url,
        )
        if blocks:
            card.divider()
            for index, block in enumerate(blocks):
                if index:
                    card.divider()
                card.text(block)
        return card

    return Pages(len(page_blocks), lambda index: build(page_blocks[index]))
