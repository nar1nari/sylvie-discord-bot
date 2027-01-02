from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

DISTRIBUTION = "sylvie-discord-bot"


def get_version() -> str:
    try:
        return version(DISTRIBUTION)
    except PackageNotFoundError:
        return "0.0.0"
