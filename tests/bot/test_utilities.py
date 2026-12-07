from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Self

import pytest
from yt_dlp.utils import YoutubeDLError

from sylvie.bot.cogs import utilities
from sylvie.exceptions import AppError


def test_max_upload_bytes_guild() -> None:
    interaction = SimpleNamespace(
        guild=SimpleNamespace(filesize_limit=50 * 1024 * 1024)
    )

    assert utilities.max_upload_bytes(interaction) == (  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        50 * 1024 * 1024 - utilities.UPLOAD_MARGIN
    )


def test_max_upload_bytes_dm() -> None:
    interaction = SimpleNamespace(guild=None)

    assert utilities.max_upload_bytes(interaction) == (  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        utilities.DM_UPLOAD_LIMIT - utilities.UPLOAD_MARGIN
    )


def test_max_upload_bytes_hard_cap() -> None:
    interaction = SimpleNamespace(
        guild=SimpleNamespace(filesize_limit=10 * 1024 * 1024 * 1024)
    )

    assert utilities.max_upload_bytes(interaction) == (  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        utilities.HARD_CAP_BYTES - utilities.UPLOAD_MARGIN
    )


def test_pick_output_file(tmp_path: Path) -> None:
    old = tmp_path / "old.mp4"
    new = tmp_path / "new.mp4"
    part = tmp_path / "new.mp4.part"
    old.write_bytes(b"")
    new.write_bytes(b"")
    part.write_bytes(b"")
    os.utime(old, (1, 1))
    os.utime(new, (2, 2))

    assert utilities._pick_output_file(str(tmp_path)) == new


def test_pick_output_file_empty(tmp_path: Path) -> None:
    with pytest.raises(AppError) as exc:
        utilities._pick_output_file(str(tmp_path))

    assert exc.value.key == "ytdlp_too_large"


def _run_download(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    extract: Any = None,
    process: Any = None,
    limit: int = 1024,
    cancel: threading.Event | None = None,
) -> Path:
    extract_result = {"id": "x"} if extract is None else extract
    process_result = {"id": "x"} if process is None else process

    class FakeYDL:
        def __init__(self, options: dict[str, Any]) -> None:
            self.options = options

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def extract_info(self, *args: Any, **kwargs: Any) -> Any:
            if isinstance(extract_result, Exception):
                raise extract_result
            return extract_result

        def process_ie_result(self, *args: Any, **kwargs: Any) -> Any:
            if isinstance(process_result, Exception):
                raise process_result
            return process_result

    monkeypatch.setattr(utilities.yt_dlp, "YoutubeDL", lambda options: FakeYDL(options))

    return utilities._download_sync(
        "https://example.com", str(tmp_path), limit, cancel or threading.Event()
    )


def test_download_sync_success(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    expected = tmp_path / "video.mp4"
    expected.write_bytes(b"data")

    assert _run_download(tmp_path, monkeypatch) == expected


def test_download_sync_playlist_forbidden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(AppError) as exc:
        _run_download(tmp_path, monkeypatch, extract={"_type": "playlist"})

    assert exc.value.key == "ytdlp_playlist_forbidden"


def test_download_sync_process_playlist_forbidden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(AppError) as exc:
        _run_download(tmp_path, monkeypatch, process={"_type": "multi_video"})

    assert exc.value.key == "ytdlp_playlist_forbidden"


def test_download_sync_youtube_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(AppError) as exc:
        _run_download(tmp_path, monkeypatch, extract=YoutubeDLError("bad"))

    assert exc.value.key == "ytdlp_failed"


def test_download_sync_too_large(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, Any] = {}

    class FakeYDL:
        def __init__(self, options: dict[str, Any]) -> None:
            captured.update(options)

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def extract_info(self, *args: Any, **kwargs: Any) -> dict[str, str]:
            captured["progress_hooks"][0](
                {"status": "downloading", "downloaded_bytes": 9999}
            )
            return {"id": "x"}

    monkeypatch.setattr(utilities.yt_dlp, "YoutubeDL", lambda options: FakeYDL(options))

    with pytest.raises(AppError) as exc:
        utilities._download_sync(
            "https://example.com", str(tmp_path), 10, threading.Event()
        )

    assert exc.value.key == "ytdlp_too_large"


def test_download_sync_cancelled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, Any] = {}

    class FakeYDL:
        def __init__(self, options: dict[str, Any]) -> None:
            captured.update(options)

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def extract_info(self, *args: Any, **kwargs: Any) -> dict[str, str]:
            captured["progress_hooks"][0]({"status": "downloading"})
            return {"id": "x"}

    cancel = threading.Event()
    cancel.set()
    monkeypatch.setattr(utilities.yt_dlp, "YoutubeDL", lambda options: FakeYDL(options))

    with pytest.raises(AppError) as exc:
        utilities._download_sync("https://example.com", str(tmp_path), 10, cancel)

    assert exc.value.key == "ytdlp_failed"


async def test_download_video_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    expected = tmp_path / "video.mp4"

    def fake_download(*args: Any) -> Path:
        return expected

    monkeypatch.setattr(utilities, "_download_sync", fake_download)

    assert await utilities.download_video("u", str(tmp_path), 10) == expected


async def test_download_video_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def slow_download(*args: Any) -> Path:
        time.sleep(0.05)
        return tmp_path / "video.mp4"

    monkeypatch.setattr(utilities, "_download_sync", slow_download)
    monkeypatch.setattr(utilities, "DOWNLOAD_TIMEOUT", 0.001)

    with pytest.raises(AppError) as exc:
        await utilities.download_video("u", str(tmp_path), 10)

    assert exc.value.key == "ytdlp_failed"
