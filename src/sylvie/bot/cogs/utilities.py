from __future__ import annotations

import asyncio
import tempfile
import threading
from pathlib import Path
from typing import TYPE_CHECKING

import discord
import yt_dlp
from discord import app_commands
from discord.ext import commands
from yt_dlp.utils import DownloadCancelled, YoutubeDLError

from sylvie.bot.i18n.loc_command import loc_command
from sylvie.exceptions import AppError
from sylvie.net import validate_url

if TYPE_CHECKING:
    from sylvie.bot import Sylvie

DM_UPLOAD_LIMIT = 10 * 1024 * 1024
HARD_CAP_BYTES = 100 * 1024 * 1024
UPLOAD_MARGIN = 256 * 1024

DOWNLOAD_TIMEOUT = 120
SOCKET_TIMEOUT = 15
MAX_CONCURRENT_DOWNLOADS = 2

PLAYLIST_TYPES = {"playlist", "multi_video"}
PARTIAL_SUFFIXES = {".part", ".ytdl", ".temp"}


class _TooLarge(DownloadCancelled):
    msg = "File exceeds upload limit"


class _Cancelled(DownloadCancelled):
    msg = "Download cancelled"


def max_upload_bytes(interaction: discord.Interaction) -> int:
    limit = interaction.guild.filesize_limit if interaction.guild else DM_UPLOAD_LIMIT
    return min(limit, HARD_CAP_BYTES) - UPLOAD_MARGIN


def _pick_output_file(output_dir: str) -> Path:
    files = [
        p
        for p in Path(output_dir).iterdir()
        if p.is_file() and p.suffix not in PARTIAL_SUFFIXES
    ]
    if not files:
        raise AppError("ytdlp_too_large")
    return max(files, key=lambda p: p.stat().st_mtime)


def _download_sync(
    url: str, output_dir: str, limit: int, cancel: threading.Event
) -> Path:
    def hook(d: dict) -> None:
        if cancel.is_set():
            raise _Cancelled
        if d.get("status") == "downloading":
            size = max(d.get("total_bytes") or 0, d.get("downloaded_bytes") or 0)
            if size > limit:
                raise _TooLarge

    opts = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "noplaylist": True,
        "cachedir": False,
        "socket_timeout": SOCKET_TIMEOUT,
        "retries": 2,
        "fragment_retries": 2,
        "max_filesize": limit,
        "allowed_extractors": ["default", "-generic"],
        "format": (
            f"b[filesize<?{limit}]/bv*[filesize<?{limit}]+ba[filesize<?{limit}]/b"
        ),
        "outtmpl": {"default": "%(id)s.%(ext)s"},
        "paths": {"home": output_dir},
        "restrictfilenames": True,
        "progress_hooks": [hook],
    }

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False, process=False)
            if not info or info.get("_type") in PLAYLIST_TYPES:
                raise AppError("ytdlp_playlist_forbidden")

            result = ydl.process_ie_result(info, download=True)
            if not result or result.get("_type") in PLAYLIST_TYPES:
                raise AppError("ytdlp_playlist_forbidden")
    except _TooLarge:
        raise AppError("ytdlp_too_large") from None
    except _Cancelled:
        raise AppError("ytdlp_failed") from None
    except YoutubeDLError:
        raise AppError("ytdlp_failed") from None

    return _pick_output_file(output_dir)


async def download_video(url: str, output_dir: str, limit: int) -> Path:
    cancel = threading.Event()
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_download_sync, url, output_dir, limit, cancel),
            timeout=DOWNLOAD_TIMEOUT,
        )
    except TimeoutError:
        raise AppError("ytdlp_failed") from None
    finally:
        cancel.set()


class Utilities(commands.Cog):
    def __init__(self, bot: Sylvie) -> None:
        self.bot = bot
        self._semaphore = asyncio.Semaphore(MAX_CONCURRENT_DOWNLOADS)
        self._active_users: set[int] = set()

    @loc_command()
    @app_commands.checks.cooldown(2, 60)
    async def ytdlp(self, interaction: discord.Interaction, *, url: str) -> None:
        if interaction.user.id in self._active_users:
            raise AppError("ytdlp_busy")

        self._active_users.add(interaction.user.id)

        try:
            await interaction.response.defer()

            url = await validate_url(url)
            limit = max_upload_bytes(interaction)

            async with self._semaphore:
                with tempfile.TemporaryDirectory() as tmp_dir:
                    file_path = await download_video(url, tmp_dir, limit)

                    if file_path.stat().st_size > limit:
                        raise AppError("ytdlp_too_large")

                    await interaction.followup.send(
                        file=discord.File(file_path, filename=file_path.name),
                    )
        finally:
            self._active_users.discard(interaction.user.id)


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(Utilities(bot))
