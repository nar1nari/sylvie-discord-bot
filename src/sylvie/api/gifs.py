from __future__ import annotations

import random
from pathlib import Path

from sylvie.exceptions import AppError
from sylvie.services.gifs import ROLEPLAY_ACTION_NAMES


class FilesystemGifRepository:
    def __init__(self, root: Path) -> None:
        self.root = root
        self._cache: dict[str, tuple[float, list[str]]] = {}

    def actions(self) -> list[str]:
        if not self.root.is_dir():
            return []

        return sorted(
            path.name
            for path in self.root.iterdir()
            if path.is_dir() and path.name in ROLEPLAY_ACTION_NAMES
        )

    def _action_dir(self, action: str) -> Path:
        if action not in ROLEPLAY_ACTION_NAMES:
            raise AppError("unknown_action", status_code=404, action=action)

        return self.root / action

    def list_gifs(self, action: str) -> list[str]:
        directory = self._action_dir(action)

        if not directory.is_dir():
            return []

        try:
            modified = directory.stat().st_mtime
        except OSError:
            return []

        cached = self._cache.get(action)
        if cached is not None and cached[0] == modified:
            return list(cached[1])

        files = sorted(
            path.name
            for path in directory.iterdir()
            if path.is_file() and path.suffix.lower() == ".gif"
        )
        self._cache[action] = (modified, files)
        return list(files)

    def random_gif(self, action: str) -> str | None:
        files = self.list_gifs(action)
        return random.choice(files) if files else None
