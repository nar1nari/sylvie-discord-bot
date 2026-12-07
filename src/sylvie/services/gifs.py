from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from sylvie.http import HTTPClient


@dataclass(frozen=True, slots=True)
class RoleplayAction:
    name: str
    needs_target: bool = True


ROLEPLAY_ACTIONS: dict[str, RoleplayAction] = {
    "hug": RoleplayAction("hug", needs_target=True),
    "kiss": RoleplayAction("kiss", needs_target=True),
    "bite": RoleplayAction("bite", needs_target=True),
    "lick": RoleplayAction("lick", needs_target=True),
    "pat": RoleplayAction("pat", needs_target=True),
    "sleep": RoleplayAction("sleep", needs_target=False),
}

ROLEPLAY_ACTION_NAMES = frozenset(ROLEPLAY_ACTIONS)


class GifClient:
    def __init__(self, client: HTTPClient, base_url: str) -> None:
        self.client = client
        self.base_url = base_url.rstrip("/")

    async def list_gifs(self, action: str) -> list[str]:
        payload: Any = await self.client.get_json(
            f"{self.base_url}/api/v1/roleplay/{action}"
        )

        if not isinstance(payload, dict):
            return []

        gifs = payload.get("gifs", [])
        if not isinstance(gifs, list):
            return []

        return [url for url in gifs if isinstance(url, str)]

    async def random_gif(self, action: str) -> str | None:
        gifs = await self.list_gifs(action)
        return random.choice(gifs) if gifs else None
