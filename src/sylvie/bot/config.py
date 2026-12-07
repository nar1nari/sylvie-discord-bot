from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

from sylvie.config import Config, _parse_guild_ids, _shared_env


@dataclass
class BotConfig(Config):
    token: str = field(default="", repr=False)
    prefix: str = "!"
    dev_guild_ids: set[int] = field(default_factory=set)

    r34_user_id: str = field(default="", repr=False)
    r34_api_key: str = field(default="", repr=False)

    api_base_url: str = "https://sylvie.nar1nari.online"

    internal_host: str = "127.0.0.1"
    internal_port: int = 8081
    internal_token: str = field(default="", repr=False)

    @classmethod
    def from_env(cls) -> BotConfig:
        load_dotenv()

        token = os.getenv("BOT_TOKEN")
        if not token:
            raise RuntimeError(
                "BOT_TOKEN is not set. Copy .env.example to .env and fill it in."
            )

        return cls(
            **_shared_env(),
            token=token,
            prefix=os.getenv("PREFIX", "!"),
            dev_guild_ids=_parse_guild_ids(os.getenv("DEV_GUILD_IDS", "")),
            r34_user_id=os.getenv("R34_USER_ID", ""),
            r34_api_key=os.getenv("R34_API_KEY", ""),
            api_base_url=os.getenv(
                "API_BASE_URL", "https://sylvie.nar1nari.online"
            ).rstrip("/"),
            internal_host=os.getenv("INTERNAL_HOST", "127.0.0.1"),
            internal_port=int(os.getenv("INTERNAL_PORT", "8081")),
            internal_token=os.getenv("INTERNAL_TOKEN", ""),
        )
