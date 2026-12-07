from __future__ import annotations

import textwrap
from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui import embeds
from sylvie.bot.ui.emojis import Emojis
from sylvie.services.music import Track

if TYPE_CHECKING:
    from sylvie.bot import Sylvie

QUEUE_ITEMS_PER_PAGE = 10


def _format_duration(seconds: float) -> str:
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def _escape_link_label(text: str) -> str:
    return text.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def _escape_link_url(url: str) -> str:
    return url.replace(" ", "%20").replace("(", "%28").replace(")", "%29")


def _track_link(track: Track, *, limit: int = 70) -> str:
    title = textwrap.shorten(track.title, limit, placeholder="…")
    return f"[**{_escape_link_label(title)}**]({_escape_link_url(track.url)})"


def _thumbnail(track: Track) -> str | None:
    return track.thumbnail if track.thumbnail else Emojis.url("MUSIC_LIBRARY", size=256)


def track_embed(bot: Sylvie, track: Track, *, locale: str | None) -> discord.Embed:
    embed = embeds.info(
        title=f"{Emojis.MUSIC_RECORD} {track.title}",
        url=track.url,
        description=bot.t("commands.music.play.single_desc", locale=locale),
    )

    if track.author:
        embed.add_field(
            name=f"{Emojis.AVATAR} {bot.t('commands.music.play.author', locale=locale)}",
            value=track.author,
            inline=True,
        )

    if track.duration:
        embed.add_field(
            name=f"{Emojis.STOPWATCH} {bot.t('commands.music.play.duration', locale=locale)}",
            value=_format_duration(track.duration),
            inline=True,
        )

    embed.set_thumbnail(url=_thumbnail(track))

    embed.set_footer(
        text=bot.t(
            "commands.music.play.requested_by",
            locale=locale,
            user=track.requester.display_name,
        ),
        icon_url=track.requester.display_avatar,
    )
    return embed


def playlist_embed(
    bot: Sylvie, tracks: list[Track], url: str, *, locale: str | None
) -> discord.Embed:
    embed = embeds.info(
        title=f"{Emojis.MUSIC_RECORD} {
            bot.t(
                'commands.music.play.playlist_desc',
                locale=locale,
                count=len(tracks),
            )
        }",
        url=url,
    )

    embed.set_thumbnail(url=_thumbnail(tracks[0]))

    embed.set_footer(
        text=bot.t(
            "commands.music.play.requested_by",
            locale=locale,
            user=tracks[0].requester.display_name,
        ),
        icon_url=tracks[0].requester.display_avatar,
    )
    return embed


def queue_embed(
    bot: Sylvie,
    tracks: list[Track],
    current: Track | None,
    locale: str | None,
    page: int,
) -> tuple[discord.Embed, int]:
    total = len(tracks)
    total_pages = max(1, (total + QUEUE_ITEMS_PER_PAGE - 1) // QUEUE_ITEMS_PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    start = page * QUEUE_ITEMS_PER_PAGE
    page_tracks = tracks[start : start + QUEUE_ITEMS_PER_PAGE]

    embed = embeds.info()

    sections: list[str] = []

    if current is not None:
        sections.append(
            f"**{Emojis.RADIO_WAVES} {bot.t('commands.music.queue.now_playing_header', locale=locale)}**\n"
            f"{_track_link(current)}"
        )

        embed.set_thumbnail(url=_thumbnail(current))

    if page_tracks:
        upcoming = [
            bot.t(
                "commands.music.queue.item",
                locale=locale,
                index=start + offset + 1,
                title=_track_link(track),
            )
            for offset, track in enumerate(page_tracks)
        ]
        sections.append(
            f"**{Emojis.MUSIC_RECORD} {bot.t('commands.music.queue.upcoming_header', locale=locale)}**\n"
            + "\n".join(upcoming)
        )
    elif current is None:
        sections.append(bot.t("commands.music.queue.empty", locale=locale))

    embed.description = "\n\n".join(sections)

    return embed, total_pages
