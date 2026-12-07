from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui.emojis import Emojis
from sylvie.db.models import Birthday
from sylvie.exceptions import AppError

from .. import embeds

if TYPE_CHECKING:
    from sylvie.bot import Sylvie

MAX_DESCRIPTION_LENGTH = 3800


def _today() -> date:
    return datetime.now().astimezone().date()


def _format_date(day: int, month: int) -> str:
    return f"{day:02d}.{month:02d}"


def _timestamp(d: date) -> int:
    return int(datetime.combine(d, datetime.min.time()).astimezone().timestamp())


def _next_occurrence(day: int, month: int, today: date) -> date:
    for candidate_year in (today.year, today.year + 1):
        try:
            candidate = date(candidate_year, month, day)
        except ValueError:
            if (month, day) != (2, 29):
                continue
            candidate = date(candidate_year, 3, 1)

        if candidate >= today:
            return candidate

    return date(
        today.year + 1,
        3 if (month, day) == (2, 29) else month,
        1 if (month, day) == (2, 29) else day,
    )


def set_embed(bot: Sylvie, day: int, month: int, locale: str | None) -> discord.Embed:
    embed = embeds.success(
        description=bot.t(
            "commands.birthday.set.success",
            locale=locale,
            date=_format_date(day, month),
        )
    )
    return embed


def get_embed(
    bot: Sylvie,
    user: discord.Member,
    day: int,
    month: int,
    year: int | None,
    locale: str | None,
) -> discord.Embed:
    next_date = _next_occurrence(day, month, _today())

    lines = [
        bot.t(
            "commands.birthday.get.date",
            locale=locale,
            date=_format_date(day, month),
        )
    ]
    if year:
        lines.append(
            bot.t(
                "commands.birthday.get.turns",
                locale=locale,
                age=next_date.year - year,
            )
        )
    lines.append(f"<t:{_timestamp(next_date)}:R>")

    embed = embeds.info(
        title=f"{Emojis.CAKE} {bot.t('commands.birthday.get.title', locale=locale, user=user.display_name)}",
        description="\n".join(lines),
    )

    return embed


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


def list_embeds(
    bot: Sylvie, guild: discord.Guild, entries: Sequence[Birthday], locale: str | None
) -> list[discord.Embed]:
    today = _today()
    rows: list[tuple[int, str]] = []
    for entry in entries:
        member = guild.get_member(entry.user_id)
        if member is None:
            continue

        next_date = _next_occurrence(entry.day, entry.month, today)
        line = bot.t(
            "commands.birthday.list.item",
            locale=locale,
            user=member.mention,
            date=_format_date(entry.day, entry.month),
            when=f"<t:{_timestamp(next_date)}:R>",
        )
        if entry.year:
            line += " " + bot.t(
                "commands.birthday.list.turns",
                locale=locale,
                age=next_date.year - entry.year,
            )
        rows.append(((next_date - today).days, line))

    if not rows:
        raise AppError("birthday_none_set")

    rows.sort(key=lambda row: row[0])
    pages = _paginate_lines([line for _, line in rows])

    return [
        embeds.info(
            title=bot.t("commands.birthday.list.title", locale=locale),
            description=description,
        )
        for description in pages
    ]


def notify_embed(
    bot: Sylvie,
    member: discord.Member | None,
    user_id: int,
    age: int | None,
    locale: str | None,
) -> discord.Embed:
    name = member.display_name if member else f"<@{user_id}>"

    description = f"{Emojis.PARTY} {bot.t('commands.birthday.notify.description', locale=locale, user=name)}"
    if age:
        description += "\n" + bot.t(
            "commands.birthday.notify.turns",
            locale=locale,
            age=age,
        )

    embed = embeds.info(
        title=f"{Emojis.CAKE} {bot.t('commands.birthday.notify.title', locale=locale)}",
        description=description,
    )
    return embed
