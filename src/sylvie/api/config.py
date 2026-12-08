from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

from sylvie.config import Config, _shared_env


def _parse_origins(raw: str) -> list[str]:
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


@dataclass
class ApiConfig(Config):
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = field(default_factory=list)

    gifs_dir: Path = Path("assets/gifs")
    web_dir: Path = Path("web/dist")
    public_base_url: str | None = None

    bot_internal_url: str | None = None
    internal_token: str = field(default="", repr=False)

    @classmethod
    def from_env(cls) -> ApiConfig:
        load_dotenv()

        public_base_url = os.getenv("PUBLIC_BASE_URL", "").rstrip("/") or None
        bot_internal_url = os.getenv("BOT_INTERNAL_URL", "").rstrip("/") or None

        return cls(
            **_shared_env(),
            host=os.getenv("API_HOST", "0.0.0.0"),
            port=int(os.getenv("API_PORT", "8000")),
            cors_origins=_parse_origins(os.getenv("CORS_ORIGINS", "")),
            gifs_dir=Path(os.getenv("GIFS_DIR", "assets/gifs")),
            web_dir=Path(os.getenv("WEB_DIR", "web/dist")),
            public_base_url=public_base_url,
            bot_internal_url=bot_internal_url,
            internal_token=os.getenv("INTERNAL_TOKEN", ""),
        )
