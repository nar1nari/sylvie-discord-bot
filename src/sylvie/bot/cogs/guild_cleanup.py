from __future__ import annotations

import logging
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
            all_settings = await session.scalars(select(GuildSettings))

            for settings in all_settings:
                if settings.guild_id in present:
                    settings.left_at = None
                elif settings.left_at is None:
                    settings.left_at = now
                elif now - settings.left_at >= GRACE_PERIOD:
                    expired.append(settings.guild_id)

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
