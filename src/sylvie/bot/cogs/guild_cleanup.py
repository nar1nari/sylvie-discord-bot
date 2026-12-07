from __future__ import annotations

import logging
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

import discord
from discord.ext import commands, tasks
from sqlalchemy import delete, select

from sylvie import db
from sylvie.db.models import GuildSettings, MemoryFact

if TYPE_CHECKING:
    from sylvie.bot import Sylvie

log = logging.getLogger(__name__)

GRACE_PERIOD = timedelta(days=7)
PURGE_INTERVAL_HOURS = 1


def classify_guilds(
    settings: Iterable[GuildSettings],
    present: set[int],
    now: datetime,
    grace: timedelta = GRACE_PERIOD,
) -> tuple[list[int], list[int], list[int]]:
    to_mark: list[int] = []
    to_reset: list[int] = []
    expired: list[int] = []

    for entry in settings:
        if entry.guild_id in present:
            if entry.left_at is not None:
                to_reset.append(entry.guild_id)
        elif entry.left_at is None:
            to_mark.append(entry.guild_id)
        elif now - entry.left_at >= grace:
            expired.append(entry.guild_id)

    return expired, to_mark, to_reset


class GuildCleanup(commands.Cog):
    def __init__(self, bot: Sylvie) -> None:
        self.bot = bot
        self.purge_left_guilds.start()

    async def cog_unload(self) -> None:
        self.purge_left_guilds.cancel()

    @commands.Cog.listener()
    async def on_guild_remove(self, guild: discord.Guild) -> None:
        async with db.session_factory.begin() as session:
            settings = await db.get_guild_settings(session, guild.id)
            settings.left_at = datetime.now(UTC).replace(tzinfo=None)

        log.info(
            "Left guild %s (%s), data kept for %s", guild.id, guild.name, GRACE_PERIOD
        )

    @tasks.loop(hours=PURGE_INTERVAL_HOURS)
    async def purge_left_guilds(self) -> None:
        present = {g.id for g in self.bot.guilds}
        if not present:
            return

        now = datetime.now(UTC).replace(tzinfo=None)
        expired: list[int] = []

        async with db.session_factory.begin() as session:
            result = await session.scalars(select(GuildSettings))
            all_settings = result.all()

            expired, to_mark, to_reset = classify_guilds(all_settings, present, now)

            for settings in all_settings:
                if settings.guild_id in to_reset:
                    settings.left_at = None
                elif settings.guild_id in to_mark:
                    settings.left_at = now

            if not expired:
                return

            await session.execute(
                delete(MemoryFact).where(MemoryFact.scope_id.in_(expired))
            )
            await session.execute(
                delete(GuildSettings).where(GuildSettings.guild_id.in_(expired))
            )

        log.info("Purged data for guilds: %s", expired)

    @purge_left_guilds.before_loop
    async def before_purge_left_guilds(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(GuildCleanup(bot))
