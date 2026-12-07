from __future__ import annotations

import asyncio
import contextlib
import functools
import logging
import random
from collections import deque
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

from sylvie.bot.i18n import get_locale
from sylvie.bot.i18n.loc_command import loc_group, loc_sub
from sylvie.bot.ui import embeds
from sylvie.bot.ui.emojis import Emojis
from sylvie.bot.ui.views.paginator import PaginatorView
from sylvie.exceptions import AppError
from sylvie.services.music import Track, create_source, search_tracks

if TYPE_CHECKING:
    from sylvie.bot import Sylvie

log = logging.getLogger(__name__)

IDLE_TIMEOUT = 180


class GuildMusicState:
    def __init__(self, bot: Sylvie, guild: discord.Guild) -> None:
        self.bot = bot
        self.guild = guild

        self.queue: deque[Track] = deque()
        self._has_item = asyncio.Event()

        self.voice_client: discord.VoiceClient | None = None
        self.current: Track | None = None
        self.text_channel: discord.abc.Messageable | None = None
        self.locale: str | None = None
        self.player_task: asyncio.Task[None] | None = None

    def enqueue(self, tracks: list[Track]) -> None:
        self.queue.extend(tracks)
        if self.queue:
            self._has_item.set()

    def shuffle(self) -> int:
        tracks = list(self.queue)
        random.shuffle(tracks)
        self.queue.clear()
        self.queue.extend(tracks)
        return len(tracks)

    async def _next_track(self) -> Track:
        while not self.queue:
            self._has_item.clear()
            await self._has_item.wait()

        return self.queue.popleft()

    def start(self) -> None:
        if self.player_task is None or self.player_task.done():
            self.player_task = asyncio.create_task(self._player_loop())

    async def _notify(self, key: str, **kwargs) -> None:
        if self.text_channel is None:
            return

        with contextlib.suppress(discord.HTTPException):
            await self.text_channel.send(self.bot.t(key, locale=self.locale, **kwargs))

    def _finish(self, done: asyncio.Future[None], error: Exception | None) -> None:
        if error:
            log.error("Player error: %s", error)

        def resolve() -> None:
            if not done.done():
                done.set_result(None)

        self.bot.loop.call_soon_threadsafe(resolve)

    async def _player_loop(self) -> None:
        try:
            while True:
                self.current = None

                try:
                    track = await asyncio.wait_for(
                        self._next_track(), timeout=IDLE_TIMEOUT
                    )
                except TimeoutError:
                    break

                if self.voice_client is None or not self.voice_client.is_connected():
                    break

                try:
                    source = await create_source(track)
                except Exception:
                    log.exception("Failed to load track %s", track.url)
                    await self._notify("errors.track_failed", title=track.title)
                    continue

                done: asyncio.Future[None] = asyncio.get_running_loop().create_future()
                self.current = track
                self.voice_client.play(
                    source, after=functools.partial(self._finish, done)
                )
                await done
        finally:
            self.current = None
            await self._disconnect()

    async def _disconnect(self) -> None:
        voice_client = self.voice_client
        self.voice_client = None

        if voice_client is not None and voice_client.is_connected():
            with contextlib.suppress(discord.HTTPException):
                await voice_client.disconnect()

    async def close(self) -> None:
        if self.player_task is not None:
            self.player_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self.player_task
            self.player_task = None

        self.queue.clear()
        self.current = None
        await self._disconnect()

    def cancel(self) -> None:
        if (
            self.player_task is not None
            and self.player_task is not asyncio.current_task()
        ):
            self.player_task.cancel()
            self.player_task = None

        self.voice_client = None
        self.queue.clear()
        self.current = None


class Music(commands.Cog):
    def __init__(self, bot: Sylvie) -> None:
        self.bot = bot
        self.states: dict[int, GuildMusicState] = {}

    def get_state(self, guild: discord.Guild) -> GuildMusicState:
        state = self.states.get(guild.id)
        if state is None:
            state = GuildMusicState(self.bot, guild)
            self.states[guild.id] = state
        return state

    async def cleanup_state(self, guild: discord.Guild) -> None:
        state = self.states.pop(guild.id, None)
        if state is not None:
            await state.close()

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        if member != self.bot.user:
            return

        if before.channel is not None and after.channel is None:
            state = self.states.pop(member.guild.id, None)
            if state is not None and state.voice_client is not None:
                state.cancel()

    def _member_voice(
        self, interaction: discord.Interaction
    ) -> discord.VoiceChannel | discord.StageChannel:
        guild = interaction.guild
        user = interaction.user

        if (
            guild is None
            or not isinstance(user, discord.Member)
            or user.voice is None
            or user.voice.channel is None
        ):
            raise AppError("no_voice_channel")

        return user.voice.channel

    @staticmethod
    def _check_voice_permissions(
        guild: discord.Guild,
        channel: discord.VoiceChannel | discord.StageChannel,
    ) -> None:
        me = guild.me
        if me is None:
            raise AppError("bot_missing_perms", perms="Connect, Speak")

        permissions = channel.permissions_for(me)
        missing = [
            name
            for name, allowed in (
                ("Connect", permissions.connect),
                ("Speak", permissions.speak),
            )
            if not allowed
        ]

        if missing:
            raise AppError("bot_missing_perms", perms=", ".join(missing))

    async def _ensure_voice(
        self, interaction: discord.Interaction
    ) -> discord.VoiceClient:
        channel = self._member_voice(interaction)
        guild = interaction.guild
        assert guild is not None

        self._check_voice_permissions(guild, channel)

        voice_client = guild.voice_client
        if voice_client is None:
            try:
                return await channel.connect()
            except discord.Forbidden as e:
                raise AppError("bot_missing_perms", perms="Connect, Speak") from e

        if (
            not isinstance(voice_client, discord.VoiceClient)
            or voice_client.channel != channel
        ):
            raise AppError("wrong_voice_channel")

        return voice_client

    def _active_voice(self, interaction: discord.Interaction) -> discord.VoiceClient:
        guild = interaction.guild
        voice_client = guild.voice_client if guild is not None else None
        if not isinstance(voice_client, discord.VoiceClient):
            raise AppError("not_playing")

        user = interaction.user
        if (
            not isinstance(user, discord.Member)
            or user.voice is None
            or user.voice.channel != voice_client.channel
        ):
            raise AppError("wrong_voice_channel")

        return voice_client

    @app_commands.guild_only()
    @loc_group("music")
    async def music(self, _interaction: discord.Interaction) -> None:
        return

    @loc_sub(music)
    async def play(self, interaction: discord.Interaction, url: str) -> None:
        assert interaction.guild is not None
        await interaction.response.defer()

        locale = get_locale(interaction)

        try:
            tracks = await search_tracks(url, interaction.user)
        except AppError:
            raise
        except Exception as e:
            raise AppError("search_failed") from e

        if not tracks:
            raise AppError("nothing_found")

        voice_client = await self._ensure_voice(interaction)

        state = self.get_state(interaction.guild)
        state.voice_client = voice_client
        channel = interaction.channel
        state.text_channel = (
            channel if isinstance(channel, discord.abc.Messageable) else None
        )
        state.locale = locale
        state.enqueue(tracks)
        state.start()

        if len(tracks) == 1:
            embed = embeds.music.track_embed(self.bot, tracks[0], locale=locale)
        else:
            embed = embeds.music.playlist_embed(
                self.bot, tracks=tracks, url=url, locale=locale
            )

        await interaction.followup.send(embed=embed)

    @loc_sub(music)
    async def skip(
        self,
        interaction: discord.Interaction,
        amount: app_commands.Range[int, 1, 100] = 1,
    ) -> None:
        assert interaction.guild is not None
        locale = get_locale(interaction)
        voice_client = self._active_voice(interaction)

        if not (voice_client.is_playing() or voice_client.is_paused()):
            raise AppError("nothing_playing")

        state = self.states.get(interaction.guild.id)

        skipped = 1
        if state is not None and amount > 1:
            to_remove = min(amount - 1, len(state.queue))
            for _ in range(to_remove):
                state.queue.popleft()
            skipped += to_remove

        voice_client.stop()

        embed = embeds.success(
            description=self.bot.t(
                "commands.music.skip.skipped", locale=locale, amount=skipped
            )
        )
        await interaction.response.send_message(embed=embed)

    @loc_sub(music)
    async def shuffle(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        locale = get_locale(interaction)
        self._active_voice(interaction)

        state = self.states.get(interaction.guild.id)
        if state is None or not state.queue:
            raise AppError("queue_empty")

        count = state.shuffle()
        embed = embeds.success(
            title=self.bot.t(
                "commands.music.shuffle.title",
                locale=locale,
            ),
            description=f"{Emojis.SHUFFLE} {
                self.bot.t('commands.music.shuffle.desc', locale=locale, count=count)
            }",
        )
        await interaction.response.send_message(embed=embed)

    @loc_sub(music)
    async def queue(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        locale = get_locale(interaction)

        state = self.states.get(interaction.guild.id)
        if state is None or (not state.queue and state.current is None):
            raise AppError("queue_empty")

        tracks = list(state.queue)
        embed, total_pages = embeds.music.queue_embed(
            self.bot, tracks, state.current, locale, 0
        )

        if total_pages == 1:
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        pages = [
            embeds.music.queue_embed(self.bot, tracks, state.current, locale, p)[0]
            for p in range(total_pages)
        ]
        view = PaginatorView(self.bot, pages, author_id=interaction.user.id)
        await interaction.response.send_message(
            embed=pages[0], view=view, ephemeral=True
        )
        view.message = await interaction.original_response()

    @loc_sub(music)
    async def stop(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        locale = get_locale(interaction)
        voice_client = self._active_voice(interaction)

        await interaction.response.defer()

        await self.cleanup_state(interaction.guild)
        if voice_client.is_connected():
            await voice_client.disconnect()

        embed = embeds.success(
            description=self.bot.t("commands.music.stop.stopped", locale=locale)
        )
        await interaction.followup.send(embed=embed)


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(Music(bot))
