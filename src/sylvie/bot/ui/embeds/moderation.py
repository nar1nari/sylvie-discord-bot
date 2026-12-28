from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui.emojis import Emojis
from sylvie.db.models import Warn

from .. import embeds

if TYPE_CHECKING:
    from sylvie.bot import Sylvie

MAX_DESCRIPTION_LENGTH = 3800


def _timestamp(value: datetime) -> int:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)

    return int(value.timestamp())


def _paginate_lines(lines: list[str]) -> list[str]:
    pages: list[str] = []
    current: list[str] = []
    current_length = 0

    for line in lines:
        if len(line) > MAX_DESCRIPTION_LENGTH:
            line = line[: MAX_DESCRIPTION_LENGTH - 1] + "…"

        extra = len(line) + (1 if current else 0)
        if current and current_length + extra > MAX_DESCRIPTION_LENGTH:
            pages.append("\n".join(current))
            current = [line]
            current_length = len(line)
            continue

        current.append(line)
        current_length += extra

    if current:
        pages.append("\n".join(current))

    return pages


def warns_embeds(
    bot: Sylvie,
    guild: discord.Guild | None,
    user: discord.User | discord.Member,
    entries: Sequence[Warn],
    locale: str | None,
) -> list[discord.Embed]:
    lines: list[str] = []

    for entry in entries:
        moderator = guild.get_member(entry.moderator_id) if guild else None
        moderator_text = moderator.mention if moderator else f"<@{entry.moderator_id}>"

        if entry.expires_at is not None:
            expires = f"<t:{_timestamp(entry.expires_at)}:R>"
        else:
            expires = bot.t("commands.warns.forever", locale=locale)

        lines.append(
            bot.t(
                "commands.warns.item",
                locale=locale,
                id=entry.warn_id,
                reason=entry.reason
                or bot.t("commands.moderation.no_reason", locale=locale),
                moderator=moderator_text,
                created=f"<t:{_timestamp(entry.created_at)}:R>",
                expires=expires,
            )
            + "\n"
        )

    pages = _paginate_lines(lines) or [""]

    return [
        embeds.info(
            title=(
                f"{Emojis.WARNING} {bot.t('commands.warns.title', locale=locale, user=user.display_name)}"
            ),
            description=description,
        ).set_thumbnail(url=user.display_avatar.url)
        for description in pages
    ]
