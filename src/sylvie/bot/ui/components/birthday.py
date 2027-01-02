from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui.emojis import Emojis
from sylvie.db.models import Birthday
from sylvie.exceptions import AppError

from .card import Card
from .pages import Pages, paginate_lines
from .semantic import info, success

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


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


def set_card(bot: Sylvie, day: int, month: int, locale: str | None) -> Card:
    next_date = _next_occurrence(day, month, _today())
    lines = [
        f"{Emojis.CALENDAR} "
        + bot.t(
            "commands.birthday.set.date",
            locale=locale,
            date=_format_date(day, month),
        ),
        f"{Emojis.HOURGLASS} "
        + bot.t(
            "commands.birthday.set.next",
            locale=locale,
            when=f"<t:{_timestamp(next_date)}:R>",
        ),
    ]
    return success(
        title=bot.t("commands.birthday.set.success", locale=locale),
        description="\n".join(lines),
    )


def get_card(
    bot: Sylvie,
    user: discord.Member,
    day: int,
    month: int,
    year: int | None,
    locale: str | None,
) -> Card:
    next_date = _next_occurrence(day, month, _today())

    lines = [
        f"{Emojis.CALENDAR} "
        + bot.t(
            "commands.birthday.get.date",
            locale=locale,
            date=_format_date(day, month),
        )
    ]
    lines.append(
        f"{Emojis.HOURGLASS} "
        + bot.t(
            "commands.birthday.get.next",
            locale=locale,
            when=f"<t:{_timestamp(next_date)}:R>",
        )
    )
    if year:
        lines.append(
            f"{Emojis.PARTY} "
            + bot.t(
                "commands.birthday.get.turns",
                locale=locale,
                age=next_date.year - year,
            )
        )

    heading = f"## {Emojis.CAKE} " + bot.t(
        "commands.birthday.get.title",
        locale=locale,
        user=user.display_name,
    )
    description = "\n".join(lines)

    card = Card(accent=discord.Colour.blue())
    avatar_url = getattr(user.display_avatar, "url", None)
    if avatar_url:
        card.add_item(
            discord.ui.Section(
                discord.ui.TextDisplay(heading),
                discord.ui.TextDisplay(description),
                accessory=discord.ui.Thumbnail(avatar_url),
            )
        )
    else:
        card.text(heading)
        card.text(description)
    return card


def list_pages(
    bot: Sylvie,
    guild: discord.Guild,
    entries: Sequence[Birthday],
    locale: str | None,
) -> Pages:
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
    chunks = paginate_lines([line for _, line in rows])
    title = f"{Emojis.CAKE} {bot.t('commands.birthday.list.title', locale=locale)}"

    return Pages.from_chunks(
        chunks,
        lambda description: info(title=title, description=description),
    )


def notify_card(
    bot: Sylvie,
    member: discord.Member | None,
    user_id: int,
    age: int | None,
    locale: str | None,
) -> Card:
    lines = [
        f"{Emojis.PARTY} "
        + bot.t(
            "commands.birthday.notify.description",
            locale=locale,
            user=member.mention if member else f"<@{user_id}>",
        ),
    ]
    if age:
        lines.append(
            f"{Emojis.GIFT} "
            + bot.t(
                "commands.birthday.notify.turns",
                locale=locale,
                age=age,
            )
        )

    heading = f"## {Emojis.CAKE} " + bot.t(
        "commands.birthday.notify.title", locale=locale
    )
    body = "\n".join(lines)

    card = Card(accent=discord.Colour.blue())
    avatar_url = (
        getattr(member.display_avatar, "url", None) if member is not None else None
    )
    if avatar_url:
        card.add_item(
            discord.ui.Section(
                discord.ui.TextDisplay(heading),
                discord.ui.TextDisplay(body),
                accessory=discord.ui.Thumbnail(avatar_url),
            )
        )
    else:
        card.text(heading)
        card.text(body)
    return card
