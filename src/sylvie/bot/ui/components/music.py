from __future__ import annotations

import textwrap
from typing import TYPE_CHECKING

import discord

from sylvie.bot.ui.emojis import Emojis
from sylvie.services.music import Track

from .card import Card
from .pages import Pages

if TYPE_CHECKING:
    from sylvie.bot import Sylvie

QUEUE_ITEMS_PER_PAGE = 10


def _escape_link_label(text: str) -> str:
    return text.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def _escape_link_url(url: str) -> str:
    return url.replace(" ", "%20").replace("(", "%28").replace(")", "%29")


def _track_link(track: Track, *, limit: int = 70) -> str:
    title = textwrap.shorten(track.title, limit, placeholder="…")
    return f"[**{_escape_link_label(title)}**]({_escape_link_url(track.url)})"


def _thumbnail(track: Track) -> str | None:
    return track.thumbnail if track.thumbnail else Emojis.url("MUSIC_LIBRARY", size=256)


def queue_pages(
    bot: Sylvie,
    tracks: list[Track],
    current: Track | None,
    locale: str | None,
) -> Pages:
    total = len(tracks)
    total_pages = max(1, (total + QUEUE_ITEMS_PER_PAGE - 1) // QUEUE_ITEMS_PER_PAGE)

    def render(page: int) -> Card:
        start = page * QUEUE_ITEMS_PER_PAGE
        page_tracks = tracks[start : start + QUEUE_ITEMS_PER_PAGE]
        card = Card(accent=discord.Colour.blue())

        if current is not None:
            now_playing = f"## {Emojis.RADIO_WAVES} " + bot.t(
                "commands.music.queue.now_playing_header", locale=locale
            )
            if thumbnail := _thumbnail(current):
                card.add_item(
                    discord.ui.Section(
                        discord.ui.TextDisplay(now_playing),
                        discord.ui.TextDisplay(_track_link(current)),
                        accessory=discord.ui.Thumbnail(thumbnail),
                    )
                )
            else:
                card.text(now_playing)
                card.text(_track_link(current))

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
            header = bot.t("commands.music.queue.upcoming_header", locale=locale)
            if current is not None:
                card.divider()
            card.text(f"## {Emojis.MUSIC_RECORD} {header}")
            card.text("\n".join(upcoming))
        elif current is None:
            card.text(bot.t("commands.music.queue.empty", locale=locale))

        return card

    return Pages(total_pages, render)
