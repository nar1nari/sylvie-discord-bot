from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


def _parse_guild_ids(raw: str) -> set[int]:
    guilds: set[int] = set()

    for gid in raw.split(","):
        gid = gid.strip()
        if gid.isdigit():
            guilds.add(int(gid))

    return guilds


def _shared_env() -> dict[str, Any]:
    return {
        "default_locale": os.getenv("DEFAULT_LOCALE", "en"),
        "db_path": Path(os.getenv("DB_PATH", "data/sylvie.db")),
        "database_url": os.getenv("DATABASE_URL") or None,
        "secret_key": os.getenv("SECRET_KEY", ""),
    }


@dataclass
class Config:
    default_locale: str = "en"
    db_path: Path = Path("data/sylvie.db")
    database_url: str | None = None
    secret_key: str = field(default="", repr=False)

    @classmethod
    def from_env(cls) -> Config:
        load_dotenv()
        return cls(**_shared_env())

    @property
    def sqlalchemy_url(self) -> str:
        if self.database_url:
            return self.database_url
        return f"sqlite+aiosqlite:///{self.db_path}"

    @property
    def is_sqlite(self) -> bool:
        return self.sqlalchemy_url.startswith("sqlite")
