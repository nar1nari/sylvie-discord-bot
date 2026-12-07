from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

import discord
import yt_dlp

from sylvie.net import is_url_like, validate_url

STREAM_OPTIONS: dict[str, Any] = {
    "format": "bestaudio/best",
    "noplaylist": True,
    "ignoreerrors": False,
    "logtostderr": False,
    "quiet": True,
    "no_warnings": True,
    "default_search": "auto",
    "allowed_extractors": ["default", "-generic"],
    "source_address": "0.0.0.0",
}

SEARCH_OPTIONS: dict[str, Any] = {
    **STREAM_OPTIONS,
    "noplaylist": False,
    "extract_flat": "in_playlist",
    "playlistend": 100,
}

FFMPEG_BEFORE_OPTIONS = (
    "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 "
    "-protocol_whitelist data,http,https,tcp,tls,crypto"
)
FFMPEG_OUTPUT_OPTIONS = "-vn"

TITLE_RESOLVE_CONCURRENCY = 5
YT_SEARCH_PREFIX = "ytsearch:"

yt_dlp.utils.bug_reports_message = lambda before=";": ""  # ty: ignore[invalid-assignment]


@dataclass(slots=True)
class Track:
    url: str
    title: str
    requester: discord.User | discord.Member
    duration: int | None = None
    author: str | None = None
    thumbnail: str | None = None


def _extract(url: str, *, flat: bool) -> dict[str, Any] | None:
    options = SEARCH_OPTIONS if flat else STREAM_OPTIONS

    with yt_dlp.YoutubeDL(options) as ydl:
        return ydl.extract_info(url, download=False)


def _extract_title(url: str) -> str | None:
    with yt_dlp.YoutubeDL(STREAM_OPTIONS) as ydl:
        data = ydl.extract_info(url, download=False, process=False)

    entry = _first_entry(data)
    return entry.get("title") if entry else None


def _first_entry(data: dict[str, Any] | None) -> dict[str, Any] | None:
    if not data:
        return None

    entries = data.get("entries")
    if entries is None:
        return data

    for entry in entries:
        if entry is not None:
            return entry

    return None


def _entry_url(entry: dict[str, Any]) -> str | None:
    return entry.get("webpage_url") or entry.get("url") or entry.get("id")


def _thumbnail(entry: dict[str, Any]) -> str | None:
    thumbnail = entry.get("thumbnail")
    if thumbnail:
        return thumbnail

    thumbnails = entry.get("thumbnails")
    if thumbnails:
        return thumbnails[-1].get("url")

    return None


def _make_track(
    entry: dict[str, Any],
    requester: discord.User | discord.Member,
    *,
    url: str,
    title: str | None,
) -> Track:
    return Track(
        url=url,
        title=title or url,
        requester=requester,
        duration=entry.get("duration"),
        author=entry.get("uploader") or entry.get("channel") or entry.get("artist"),
        thumbnail=_thumbnail(entry),
    )


async def _resolve_title(url: str, sem: asyncio.Semaphore) -> str | None:
    async with sem:
        try:
            url = await validate_url(url)
            return await asyncio.to_thread(_extract_title, url)
        except Exception:  # noqa: BLE001
            return None


async def _build_track(
    entry: dict[str, Any],
    requester: discord.User | discord.Member,
    sem: asyncio.Semaphore,
) -> Track | None:
    url = _entry_url(entry)
    if not url:
        return None

    title = entry.get("title")
    if not title:
        title = await _resolve_title(url, sem)

    return _make_track(entry, requester, url=url, title=title)


async def _prepare_query(query: str) -> str:
    query = query.strip()
    if is_url_like(query):
        return await validate_url(query)
    return f"{YT_SEARCH_PREFIX}{query}"


async def search_tracks(
    query: str, requester: discord.User | discord.Member
) -> list[Track]:
    query = await _prepare_query(query)

    data = await asyncio.to_thread(_extract, query, flat=True)
    if not data:
        return []

    entries = data.get("entries")
    if entries is None:
        entries = [data]

    sem = asyncio.Semaphore(TITLE_RESOLVE_CONCURRENCY)
    built = await asyncio.gather(
        *(_build_track(entry, requester, sem) for entry in entries if entry is not None)
    )

    return [track for track in built if track is not None]


async def create_source(track: Track) -> discord.AudioSource:
    url = await validate_url(track.url)
    data = await asyncio.to_thread(_extract, url, flat=False)
    entry = _first_entry(data)
    stream_url = entry.get("url") if entry else None

    if not stream_url:
        raise RuntimeError(f"no playable data for {track.url!r}")

    stream_url = await validate_url(stream_url)

    return discord.PCMVolumeTransformer(
        discord.FFmpegPCMAudio(
            source=stream_url,
            before_options=FFMPEG_BEFORE_OPTIONS,
            options=FFMPEG_OUTPUT_OPTIONS,
        ),
        volume=0.5,
    )
