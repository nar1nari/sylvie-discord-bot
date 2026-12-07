from __future__ import annotations

import os
from pathlib import Path

import pytest

from sylvie.api.gifs import FilesystemGifRepository
from sylvie.exceptions import AppError


def _repo(tmp_path: Path) -> FilesystemGifRepository:
    root = tmp_path / "gifs"
    (root / "hug").mkdir(parents=True)
    (root / "sleep").mkdir()
    (root / "other").mkdir()
    return FilesystemGifRepository(root)


def test_actions_filters_roleplay_names(tmp_path: Path) -> None:
    repo = _repo(tmp_path)

    assert repo.actions() == ["hug", "sleep"]


def test_actions_missing_root(tmp_path: Path) -> None:
    repo = FilesystemGifRepository(tmp_path / "missing")

    assert repo.actions() == []


def test_list_gifs_sorted_and_filtered(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo.root / "hug" / "b.gif").write_bytes(b"")
    (repo.root / "hug" / "a.gif").write_bytes(b"")
    (repo.root / "hug" / "x.png").write_bytes(b"")

    assert repo.list_gifs("hug") == ["a.gif", "b.gif"]


def test_list_gifs_missing_directory(tmp_path: Path) -> None:
    repo = FilesystemGifRepository(tmp_path / "gifs")

    assert repo.list_gifs("hug") == []


def test_list_gifs_unknown_action(tmp_path: Path) -> None:
    repo = _repo(tmp_path)

    with pytest.raises(AppError) as exc:
        repo.list_gifs("unknown")

    assert exc.value.key == "unknown_action"
    assert exc.value.status_code == 404


def test_list_gifs_cache_invalidated(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    directory = repo.root / "hug"
    (directory / "a.gif").write_bytes(b"")

    assert repo.list_gifs("hug") == ["a.gif"]

    (directory / "b.gif").write_bytes(b"")
    os.utime(directory, (1_000_000, 1_000_000))

    assert repo.list_gifs("hug") == ["a.gif", "b.gif"]


def test_random_gif(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo(tmp_path)
    (repo.root / "hug" / "a.gif").write_bytes(b"")
    (repo.root / "hug" / "b.gif").write_bytes(b"")
    monkeypatch.setattr("sylvie.api.gifs.random.choice", lambda items: items[-1])

    assert repo.random_gif("hug") == "b.gif"


def test_random_gif_empty(tmp_path: Path) -> None:
    repo = _repo(tmp_path)

    assert repo.random_gif("hug") is None
