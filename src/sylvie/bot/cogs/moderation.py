from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterable
from datetime import UTC, datetime
from time import monotonic
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import delete, select

from sylvie import db
from sylvie.bot.i18n import get_locale
from sylvie.bot.i18n.loc_command import loc_command
from sylvie.bot.ui import components
from sylvie.bot.ui.emojis import Emojis
from sylvie.bot.ui.views.base import CardView
from sylvie.bot.ui.views.paginator import send_pages
from sylvie.db.models import ScheduledUnban, Warn
from sylvie.exceptions import AppError
from sylvie.services.durations import parse_duration, parse_timeout

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


log = logging.getLogger(__name__)

PURGEABLE_CHANNELS = (
    discord.TextChannel,
    discord.Thread,
    discord.VoiceChannel,
    discord.StageChannel,
)

MAX_AUTOCOMPLETE_CHOICES = 25
UNBAN_CHECK_INTERVAL_MINUTES = 1
BAN_CACHE_TTL_SECONDS = 30.0


def _timestamp(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)

    return f"<t:{int(value.timestamp())}:R>"


def build_unban_choices(
    users: Iterable[discord.User], query: str
) -> list[app_commands.Choice[str]]:
    needle = query.casefold()
    choices: list[app_commands.Choice[str]] = []

    for user in users:
        label = f"{user} ({user.id})"
        if needle and needle not in label.casefold() and needle not in str(user.id):
            continue

        choices.append(app_commands.Choice(name=label[:100], value=str(user.id)))
        if len(choices) >= MAX_AUTOCOMPLETE_CHOICES:
            break

    return choices


def is_active_warning(warning: Warn, now: datetime) -> bool:
    return warning.expires_at is None or warning.expires_at > now


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _reason_detail(bot: Sylvie, reason: str, locale: str | None) -> str:
    return f"{Emojis.INFO} " + bot.t(
        "commands.moderation.reason",
        locale=locale,
        reason=reason,
    )


def _expires_detail(bot: Sylvie, expires: str, locale: str | None) -> str:
    return f"{Emojis.HOURGLASS} " + bot.t(
        "commands.moderation.expires",
        locale=locale,
        expires=expires,
    )


class Moderation(commands.Cog):
    def __init__(self, bot: Sylvie) -> None:
        self.bot = bot
        self._ban_cache: dict[int, tuple[float, list[discord.User]]] = {}
        self._ban_cache_lock = asyncio.Lock()

    async def cog_load(self) -> None:
        self.process_unbans.start()

    async def cog_unload(self) -> None:
        self.process_unbans.cancel()

    def _invalidate_ban_cache(self, guild_id: int) -> None:
        self._ban_cache.pop(guild_id, None)

    async def _banned_users(self, guild: discord.Guild) -> list[discord.User]:
        now = monotonic()
        cached = self._ban_cache.get(guild.id)

        if cached is not None and now - cached[0] < BAN_CACHE_TTL_SECONDS:
            return cached[1]

        async with self._ban_cache_lock:
            now = monotonic()
            cached = self._ban_cache.get(guild.id)

            if cached is not None and now - cached[0] < BAN_CACHE_TTL_SECONDS:
                return cached[1]

            try:
                users = [entry.user async for entry in guild.bans(limit=1000)]
            except discord.HTTPException:
                return []

            self._ban_cache[guild.id] = (monotonic(), users)
            return users

    def can_moderate_user(self, author: discord.Member, target: discord.Member) -> bool:
        guild = author.guild

        if target == author:
            raise AppError("mod_self")
        if target.id == guild.owner_id:
            raise AppError("mod_owner")
        if target == guild.me:
            raise AppError("mod_me")
        if author.id != guild.owner_id and target.top_role >= author.top_role:
            raise AppError("mod_role_greater")
        return True

    def format_reason(
        self, reason: str | None, author: discord.Member | discord.User
    ) -> str:
        text = f"{reason or '-'} (by: {author.display_name})"
        return text[:512]

    async def _schedule_unban(
        self,
        guild_id: int,
        user_id: int,
        expires_at: datetime,
        reason: str,
    ) -> None:
        async with db.session_factory.begin() as session:
            await db.get_guild_settings(session, guild_id)
            entry = await session.get(ScheduledUnban, (guild_id, user_id))

            if entry is None:
                session.add(
                    ScheduledUnban(
                        guild_id=guild_id,
                        user_id=user_id,
                        expires_at=expires_at,
                        reason=reason,
                    )
                )
            else:
                entry.expires_at = expires_at
                entry.reason = reason

    async def _cancel_unban(self, guild_id: int, user_id: int) -> None:
        async with db.session_factory.begin() as session:
            await session.execute(
                delete(ScheduledUnban).where(
                    ScheduledUnban.guild_id == guild_id,
                    ScheduledUnban.user_id == user_id,
                )
            )

    async def _add_warning(
        self,
        guild_id: int,
        user_id: int,
        moderator_id: int,
        reason: str,
        expires_at: datetime | None,
    ) -> int:
        async with db.session_factory.begin() as session:
            settings = await db.get_guild_settings(session, guild_id)
            settings.warn_sequence += 1

            warning = Warn(
                guild_id=guild_id,
                warn_id=settings.warn_sequence,
                user_id=user_id,
                moderator_id=moderator_id,
                reason=reason,
                created_at=_now(),
                expires_at=expires_at,
            )
            session.add(warning)
            await session.flush()

            return warning.warn_id

    async def _active_warnings(
        self, guild_id: int, user_id: int, now: datetime
    ) -> list[Warn]:
        async with db.get_session() as session:
            result = await session.scalars(
                select(Warn)
                .where(
                    Warn.guild_id == guild_id,
                    Warn.user_id == user_id,
                    (Warn.expires_at.is_(None)) | (Warn.expires_at > now),
                )
                .order_by(Warn.created_at.asc(), Warn.warn_id.asc())
            )

            return list(result)

    async def _remove_warning(self, guild_id: int, warn_id: int) -> Warn | None:
        async with db.session_factory.begin() as session:
            warning = await session.scalar(
                select(Warn).where(
                    Warn.guild_id == guild_id,
                    Warn.warn_id == warn_id,
                )
            )

            if warning is None:
                return None

            await session.delete(warning)
            return warning

    @tasks.loop(minutes=UNBAN_CHECK_INTERVAL_MINUTES)
    async def process_unbans(self) -> None:
        try:
            await self._process_due_unbans()
        except Exception:
            log.exception("Failed to process scheduled unbans")

    async def _process_due_unbans(self) -> None:
        now = _now()

        async with db.get_session() as session:
            due = list(
                await session.scalars(
                    select(ScheduledUnban).where(ScheduledUnban.expires_at <= now)
                )
            )

        for entry in due:
            guild = self.bot.get_guild(entry.guild_id)

            if guild is None:
                continue

            try:
                await guild.unban(discord.Object(id=entry.user_id), reason=entry.reason)
            except discord.NotFound:
                pass
            except discord.HTTPException:
                log.exception(
                    "Failed to unban %s in guild %s",
                    entry.user_id,
                    entry.guild_id,
                )
                continue

            self._invalidate_ban_cache(entry.guild_id)

            try:
                await self._cancel_unban(entry.guild_id, entry.user_id)
            except Exception:
                log.exception(
                    "Failed to remove scheduled unban for %s in guild %s",
                    entry.user_id,
                    entry.guild_id,
                )

    @process_unbans.before_loop
    async def before_process_unbans(self) -> None:
        await self.bot.wait_until_ready()

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User) -> None:
        self._invalidate_ban_cache(guild.id)

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User) -> None:
        self._invalidate_ban_cache(guild.id)

        try:
            await self._cancel_unban(guild.id, user.id)
        except Exception:
            log.exception(
                "Failed to cancel scheduled unban for %s in guild %s",
                user.id,
                guild.id,
            )

    @loc_command()
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_messages=True)
    @app_commands.checks.bot_has_permissions(
        manage_messages=True, read_message_history=True
    )
    @app_commands.default_permissions(manage_messages=True)
    async def clear(
        self,
        interaction: discord.Interaction,
        amount: app_commands.Range[int, 1, 100],
        *,
        reason: app_commands.Range[str, 1, 400] | None,
    ) -> None:
        if not isinstance(interaction.channel, PURGEABLE_CHANNELS):
            raise AppError("clear_unsupported_channel")

        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(
            limit=amount, reason=self.format_reason(reason, interaction.user)
        )

        message = await interaction.followup.send(
            view=CardView(
                components.success(
                    description=self.bot.t(
                        "commands.clear.deleted",
                        locale=get_locale(interaction),
                        amount=len(deleted),
                    )
                )
            ),
            ephemeral=True,
            wait=True,
        )
        await message.delete(delay=5)

    @loc_command()
    @app_commands.checks.has_permissions(kick_members=True)
    @app_commands.checks.bot_has_permissions(kick_members=True)
    @app_commands.default_permissions(kick_members=True)
    @app_commands.guild_only()
    async def kick(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        *,
        reason: app_commands.Range[str, 1, 400] | None,
    ) -> None:
        assert isinstance(interaction.user, discord.Member)
        locale = get_locale(interaction)
        if self.can_moderate_user(interaction.user, member):
            await interaction.response.defer()
            await member.kick(reason=self.format_reason(reason, interaction.user))

            details = []
            if reason:
                details.append(_reason_detail(self.bot, reason, locale))
            card = components.success(
                title=self.bot.t("commands.kick.title", locale),
                description=f"{Emojis.DOOR_OPEN} {
                    self.bot.t(
                        'commands.kick.desc',
                        locale=locale,
                        member=member.mention,
                    )
                }",
                extra=details,
            )

            await interaction.followup.send(view=CardView(card))

    @loc_command()
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.checks.bot_has_permissions(ban_members=True)
    @app_commands.default_permissions(ban_members=True)
    @app_commands.guild_only()
    async def ban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        duration: str | None = None,
        *,
        reason: app_commands.Range[str, 1, 400] | None = None,
    ) -> None:
        assert interaction.guild is not None
        assert isinstance(interaction.user, discord.Member)

        locale = get_locale(interaction)

        self.can_moderate_user(interaction.user, member)

        delta = parse_duration(duration) if duration is not None else None
        expires_at = _now() + delta if delta is not None else None
        reason_text = self.format_reason(reason, interaction.user)

        await interaction.response.defer()

        if expires_at is None:
            await self._cancel_unban(interaction.guild.id, member.id)
        else:
            await self._schedule_unban(
                interaction.guild.id,
                member.id,
                expires_at,
                reason_text,
            )

        try:
            await member.ban(reason=reason_text)
        except discord.Forbidden:
            if expires_at is not None:
                await self._cancel_unban(interaction.guild.id, member.id)
            raise
        except Exception:
            if expires_at is not None:
                log.exception(
                    "Ban failed after scheduling a temporary unban for %s in guild %s",
                    member.id,
                    interaction.guild.id,
                )
            raise

        self._invalidate_ban_cache(interaction.guild.id)

        details = []
        if expires_at is not None:
            details.append(_expires_detail(self.bot, _timestamp(expires_at), locale))
        if reason:
            details.append(_reason_detail(self.bot, reason, locale))

        card = components.success(
            title=self.bot.t("commands.ban.title", locale),
            description=f"{Emojis.LAW} {
                self.bot.t(
                    'commands.ban.desc',
                    locale=locale,
                    member=member.mention,
                )
            }",
            extra=details,
        )

        await interaction.followup.send(view=CardView(card))

    @loc_command()
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.checks.bot_has_permissions(ban_members=True)
    @app_commands.default_permissions(ban_members=True)
    @app_commands.guild_only()
    async def unban(
        self,
        interaction: discord.Interaction,
        member: str,
        *,
        reason: app_commands.Range[str, 1, 400] | None = None,
    ) -> None:
        assert interaction.guild is not None
        locale = get_locale(interaction)

        try:
            user_id = int(member)
        except ValueError:
            raise AppError("bad_argument", argument=member) from None

        if user_id <= 0:
            raise AppError("bad_argument", argument=member)

        await interaction.response.defer()

        target = discord.Object(id=user_id)

        try:
            await interaction.guild.fetch_ban(target)
        except discord.NotFound:
            raise AppError("not_banned", member=member) from None

        await interaction.guild.unban(
            target, reason=self.format_reason(reason, interaction.user)
        )
        await self._cancel_unban(interaction.guild.id, user_id)
        self._invalidate_ban_cache(interaction.guild.id)

        card = components.success(
            title=self.bot.t("commands.unban.title", locale),
            description=f"{Emojis.LAW} {
                self.bot.t(
                    'commands.unban.desc',
                    locale=locale,
                    member=f'<@{user_id}>',
                )
            }",
        )
        await interaction.followup.send(view=CardView(card))

    @unban.autocomplete("member")
    async def unban_autocomplete(
        self, interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:
        if interaction.guild is None:
            return []

        users = await self._banned_users(interaction.guild)

        return build_unban_choices(users, current)

    @loc_command()
    @app_commands.checks.has_permissions(moderate_members=True)
    @app_commands.checks.bot_has_permissions(moderate_members=True)
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.guild_only()
    async def mute(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        duration: str,
        *,
        reason: app_commands.Range[str, 1, 400] | None = None,
    ) -> None:
        assert isinstance(interaction.user, discord.Member)
        locale = get_locale(interaction)

        self.can_moderate_user(interaction.user, member)

        delta = parse_timeout(duration)
        until = discord.utils.utcnow() + delta

        await interaction.response.defer()
        await member.timeout(until, reason=self.format_reason(reason, interaction.user))

        details = [_expires_detail(self.bot, _timestamp(until), locale)]
        if reason:
            details.append(_reason_detail(self.bot, reason, locale))
        card = components.success(
            title=self.bot.t("commands.mute.title", locale),
            description=f"{Emojis.MUTE} {
                self.bot.t(
                    'commands.mute.desc',
                    locale=locale,
                    member=member.mention,
                )
            }",
            extra=details,
        )

        await interaction.followup.send(view=CardView(card))

    @loc_command()
    @app_commands.checks.has_permissions(moderate_members=True)
    @app_commands.checks.bot_has_permissions(moderate_members=True)
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.guild_only()
    async def unmute(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
    ) -> None:
        assert isinstance(interaction.user, discord.Member)
        locale = get_locale(interaction)

        self.can_moderate_user(interaction.user, member)

        if not member.is_timed_out():
            raise AppError("not_muted", member=member.mention)

        await interaction.response.defer()
        await member.timeout(None, reason=self.format_reason(None, interaction.user))

        card = components.success(
            title=self.bot.t("commands.unmute.title", locale),
            description=f"{Emojis.MICROPHONE} {
                self.bot.t(
                    'commands.unmute.desc',
                    locale=locale,
                    member=member.mention,
                )
            }",
        )
        await interaction.followup.send(view=CardView(card))

    @loc_command()
    @app_commands.checks.has_permissions(moderate_members=True)
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.guild_only()
    async def warn(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        duration: str | None = None,
        *,
        reason: app_commands.Range[str, 1, 400] | None = None,
    ) -> None:
        assert interaction.guild is not None
        assert isinstance(interaction.user, discord.Member)
        locale = get_locale(interaction)

        self.can_moderate_user(interaction.user, member)

        delta = parse_duration(duration) if duration is not None else None
        expires_at = _now() + delta if delta is not None else None

        await interaction.response.defer()

        await self._add_warning(
            interaction.guild.id,
            member.id,
            interaction.user.id,
            reason or "",
            expires_at,
        )
        details = []
        if expires_at is not None:
            details.append(_expires_detail(self.bot, _timestamp(expires_at), locale))
        if reason:
            details.append(_reason_detail(self.bot, reason, locale))

        card = components.success(
            title=self.bot.t("commands.warn.title", locale),
            description=f"{Emojis.WARNING} {
                self.bot.t(
                    'commands.warn.desc',
                    locale=locale,
                    member=member.mention,
                )
            }",
            extra=details,
        )

        await interaction.followup.send(
            view=CardView(card),
            allowed_mentions=discord.AllowedMentions(users=[member]),  # ty: ignore[invalid-argument-type]
        )

    @loc_command()
    @app_commands.guild_only()
    async def warns(
        self,
        interaction: discord.Interaction,
        member: discord.User,
    ) -> None:
        assert interaction.guild is not None
        await interaction.response.defer(ephemeral=True)
        locale = get_locale(interaction)

        entries = await self._active_warnings(interaction.guild.id, member.id, _now())
        pages = components.moderation.warns_pages(
            self.bot, interaction.guild, member, entries, locale
        )
        await send_pages(
            interaction,
            pages,
            bot=self.bot,
            author_id=interaction.user.id,
            ephemeral=True,
        )

    @loc_command()
    @app_commands.checks.has_permissions(moderate_members=True)
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.guild_only()
    async def remwarn(
        self,
        interaction: discord.Interaction,
        warn_id: int,
    ) -> None:
        assert interaction.guild is not None
        locale = get_locale(interaction)

        if warn_id <= 0:
            raise AppError("warn_not_found", warn_id=warn_id)

        await interaction.response.defer()

        removed = await self._remove_warning(interaction.guild.id, warn_id)
        if removed is None:
            raise AppError("warn_not_found", warn_id=warn_id)

        target = interaction.guild.get_member(removed.user_id)
        target_text = target.mention if target else f"<@{removed.user_id}>"

        card = components.success(
            title=self.bot.t("commands.remwarn.title", locale),
            description=f"{Emojis.WARNING} "
            + self.bot.t(
                "commands.remwarn.desc",
                locale=locale,
                id=warn_id,
                user=target_text,
            ),
        )
        await interaction.followup.send(view=CardView(card))


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(Moderation(bot))
