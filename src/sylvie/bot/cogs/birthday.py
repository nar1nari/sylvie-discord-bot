from __future__ import annotations

import calendar
import logging
from collections import defaultdict
from datetime import date, datetime
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import and_, delete, or_, select

from sylvie import db
from sylvie.bot.i18n import get_locale
from sylvie.bot.i18n.loc_command import loc_group, loc_sub
from sylvie.bot.ui import embeds
from sylvie.bot.ui.views.paginator import PaginatorView
from sylvie.db.models import Birthday as BirthdayModel
from sylvie.db.models import GuildSettings
from sylvie.exceptions import AppError

if TYPE_CHECKING:
    from sylvie.bot import Sylvie

log = logging.getLogger(__name__)

NOTIFY_INTERVAL_MINUTES = 5


def _today() -> date:
    return datetime.now().astimezone().date()


def _validate_date(day: int, month: int, year: int | None) -> None:
    try:
        date(year or 2000, month, day)
    except ValueError:
        raise AppError("birthday_invalid_date")

    if year is not None and not 1900 <= year <= _today().year:
        raise AppError("birthday_invalid_year")


def _is_birthday_today(today: date):
    cond = and_(BirthdayModel.month == today.month, BirthdayModel.day == today.day)
    if (today.month, today.day) == (3, 1) and not calendar.isleap(today.year):
        cond = or_(cond, and_(BirthdayModel.month == 2, BirthdayModel.day == 29))
    return cond


def build_notification_plan(
    entries: list[tuple[int, int, int | None]],
    settings_by_guild: dict[int, tuple[bool, int | None]],
) -> dict[int, list[tuple[int, int | None]]]:
    plan: dict[int, list[tuple[int, int | None]]] = defaultdict(list)

    for guild_id, user_id, year in entries:
        settings = settings_by_guild.get(guild_id)
        if settings is None or not settings[0]:
            continue
        plan[guild_id].append((user_id, year))

    return dict(plan)


class Birthday(commands.Cog):
    def __init__(self, bot: Sylvie) -> None:
        self.bot = bot
        self.check_birthdays.start()

    async def cog_unload(self) -> None:
        self.check_birthdays.cancel()

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        async with db.session_factory.begin() as session:
            await session.execute(
                delete(BirthdayModel).where(
                    BirthdayModel.guild_id == member.guild.id,
                    BirthdayModel.user_id == member.id,
                )
            )

        log.info("Removed birthday data for %s in guild %s", member.id, member.guild.id)

    @app_commands.guild_only()
    @loc_group("birthday")
    async def birthday(self, _interaction: discord.Interaction) -> None:
        return

    @loc_sub(birthday, "set")
    async def birthday_set(
        self,
        interaction: discord.Interaction,
        day: app_commands.Range[int, 1, 31],
        month: app_commands.Range[int, 1, 12],
        year: int | None = None,
    ) -> None:
        assert interaction.guild is not None
        locale = get_locale(interaction)
        _validate_date(day, month, year)

        async with db.session_factory.begin() as session:
            await db.get_guild_settings(session, interaction.guild.id)
            await session.merge(
                BirthdayModel(
                    guild_id=interaction.guild.id,
                    user_id=interaction.user.id,
                    day=day,
                    month=month,
                    year=year,
                )
            )

        await interaction.response.send_message(
            embed=embeds.birthday.set_embed(self.bot, day, month, locale)
        )

    @loc_sub(birthday, "remove")
    async def birthday_remove(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        locale = get_locale(interaction)

        async with db.session_factory.begin() as session:
            entry = await session.get(
                BirthdayModel, (interaction.guild.id, interaction.user.id)
            )
            if entry is None:
                raise AppError("birthday_not_set")
            await session.delete(entry)

        embed = embeds.success(
            description=self.bot.t("commands.birthday.remove.success", locale=locale)
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @loc_sub(birthday, "get")
    async def birthday_get(
        self, interaction: discord.Interaction, user: discord.Member
    ) -> None:
        assert interaction.guild is not None
        locale = get_locale(interaction)

        async with db.session_factory() as session:
            entry = await session.get(BirthdayModel, (interaction.guild.id, user.id))

        if entry is None:
            raise AppError("birthday_not_set")

        await interaction.response.send_message(
            embed=embeds.birthday.get_embed(
                self.bot, user, entry.day, entry.month, entry.year, locale
            ),
            ephemeral=True,
        )

    @loc_sub(birthday, "list")
    async def birthday_list(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        locale = get_locale(interaction)

        async with db.session_factory() as session:
            result = await session.scalars(
                select(BirthdayModel).where(
                    BirthdayModel.guild_id == interaction.guild.id
                )
            )
            entries = result.all()

        pages = embeds.birthday.list_embeds(
            self.bot, interaction.guild, entries, locale
        )

        if len(pages) == 1:
            await interaction.response.send_message(embed=pages[0], ephemeral=True)
            return

        view = PaginatorView(self.bot, pages, author_id=interaction.user.id)
        await interaction.response.send_message(
            embed=pages[0], view=view, ephemeral=True
        )
        view.message = await interaction.original_response()

    @tasks.loop(minutes=NOTIFY_INTERVAL_MINUTES)
    async def check_birthdays(self) -> None:
        today = _today()

        async with db.session_factory() as session:
            result = await session.execute(
                select(
                    BirthdayModel.guild_id,
                    BirthdayModel.user_id,
                    BirthdayModel.year,
                ).where(
                    _is_birthday_today(today),
                    or_(
                        BirthdayModel.last_notified_on.is_(None),
                        BirthdayModel.last_notified_on != today,
                    ),
                )
            )
            entries = [
                (guild_id, user_id, year) for guild_id, user_id, year in result.all()
            ]

            if not entries:
                return

            guild_ids = {guild_id for guild_id, _, _ in entries}
            settings_result = await session.execute(
                select(
                    GuildSettings.guild_id,
                    GuildSettings.birthday_notifications_enabled,
                    GuildSettings.birthday_channel_id,
                ).where(GuildSettings.guild_id.in_(guild_ids))
            )
            settings_by_guild = {
                guild_id: (enabled, channel_id)
                for guild_id, enabled, channel_id in settings_result
            }

        by_guild = build_notification_plan(entries, settings_by_guild)

        for guild_id, guild_entries in by_guild.items():
            _, channel_id = settings_by_guild[guild_id]

            guild = self.bot.get_guild(guild_id)
            if guild is None:
                continue

            channel = self._resolve_channel(guild, channel_id)
            if channel is None:
                continue

            locale = str(guild.preferred_locale)

            for user_id, year in guild_entries:
                member = guild.get_member(user_id)
                mention = member.mention if member else f"<@{user_id}>"
                age = today.year - year if year else None

                embed = embeds.birthday.notify_embed(
                    self.bot, member, user_id, age, locale
                )

                try:
                    await channel.send(
                        content=mention,
                        embed=embed,
                        allowed_mentions=discord.AllowedMentions(
                            users=True, roles=False, everyone=False
                        ),
                    )
                except discord.HTTPException as e:
                    log.error(
                        "Failed to send birthday notification to %s in guild %s",
                        user_id,
                        guild_id,
                        exc_info=e,
                    )
                    continue

                async with db.session_factory.begin() as session:
                    entry = await session.get(BirthdayModel, (guild_id, user_id))
                    if entry is not None:
                        entry.last_notified_on = today

    @check_birthdays.error
    async def check_birthdays_error(self, error: BaseException) -> None:
        log.error("Birthday notification loop failed", exc_info=error)

    @check_birthdays.before_loop
    async def before_check_birthdays(self) -> None:
        await self.bot.wait_until_ready()

    @staticmethod
    def _resolve_channel(
        guild: discord.Guild, channel_id: int | None
    ) -> discord.abc.Messageable | None:
        channel = guild.get_channel(channel_id) if channel_id else None
        if isinstance(channel, discord.TextChannel):
            return channel
        return guild.system_channel


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(Birthday(bot))
