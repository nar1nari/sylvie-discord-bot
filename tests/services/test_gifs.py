from __future__ import annotations

from typing import Any

import pytest

from sylvie.services.gifs import GifClient
from tests.fakes import FakeResponse, FakeSession


class FakeHTTP:
    def __init__(self, payload: Any) -> None:
        self.session = FakeSession(FakeResponse(payload))

    async def get_json(self, url: str, **kwargs: Any) -> Any:
        response = self.session.get(url, **kwargs)
        async with response as result:
            return await result.json()


def _client(payload: Any) -> tuple[GifClient, FakeHTTP]:
    http = FakeHTTP(payload)
    return GifClient(http, "https://api.example/"), http  # ty: ignore[invalid-argument-type]


async def test_list_gifs_filters_strings() -> None:
    client, _ = _client({"gifs": ["https://a.gif", 1, "https://b.gif"]})

    assert await client.list_gifs("hug") == ["https://a.gif", "https://b.gif"]


async def test_list_gifs_uses_stripped_base_url() -> None:
    client, http = _client({"gifs": []})

    await client.list_gifs("hug")

    assert http.session.calls[0][0] == "https://api.example/api/v1/roleplay/hug"


async def test_list_gifs_non_dict() -> None:
    client, _ = _client([])

    assert await client.list_gifs("hug") == []


async def test_list_gifs_non_list_value() -> None:
    client, _ = _client({"gifs": "nope"})

    assert await client.list_gifs("hug") == []


async def test_random_gif_none_when_empty() -> None:
    client, _ = _client({"gifs": []})

    assert await client.random_gif("hug") is None


async def test_random_gif_choice(monkeypatch: pytest.MonkeyPatch) -> None:
    client, _ = _client({"gifs": ["a", "b"]})
    monkeypatch.setattr("sylvie.services.gifs.random.choice", lambda items: items[1])

    assert await client.random_gif("hug") == "b"
