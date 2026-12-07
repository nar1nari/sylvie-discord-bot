from __future__ import annotations

from typing import Any

import pytest

from sylvie.exceptions import AppError
from sylvie.services.booru import BLOCKED_TAGS, BooruClient


class FakeHTTP:
    def __init__(self, payload: Any) -> None:
        self.payload = payload
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def get_json(self, url: str, **kwargs: Any) -> Any:
        self.calls.append((url, kwargs))
        return self.payload


async def test_random_post_maps_fields() -> None:
    http = FakeHTTP(
        [
            {
                "id": 7,
                "file_url": "https://img/7.jpg",
                "source": "  https://src  ",
                "tags": "a b",
            }
        ]
    )
    client = BooruClient(http, "https://booru.example")  # ty: ignore[invalid-argument-type]

    post = await client.random_post("cat dog")

    assert post is not None
    assert post.id == 7
    assert post.file_url == "https://img/7.jpg"
    assert post.source == "https://src"
    assert post.tags == "a b"


async def test_random_post_params_include_negated_blocked_tags() -> None:
    http = FakeHTTP([{"id": 1, "file_url": "u", "tags": ""}])
    client = BooruClient(
        http,  # ty: ignore[invalid-argument-type]
        "https://booru.example",
        {"user_id": "u", "api_key": "k"},
    )

    await client.random_post("cat")

    url, kwargs = http.calls[0]
    assert url == "https://booru.example"
    params = kwargs["params"]
    assert params["user_id"] == "u"
    assert params["api_key"] == "k"
    assert params["tags"].startswith("sort:random cat ")
    for tag in BLOCKED_TAGS:
        assert f"-{tag}" in params["tags"]


async def test_random_post_blocked_tags_raise() -> None:
    client = BooruClient(FakeHTTP([]), "https://booru.example")  # ty: ignore[invalid-argument-type]

    with pytest.raises(AppError) as exc:
        await client.random_post("cat loli gore")

    assert exc.value.key == "booru_blocked_tags"
    assert exc.value.kwargs == {"tags": "loli gore"}


async def test_random_post_empty_response() -> None:
    client = BooruClient(FakeHTTP([]), "https://booru.example")  # ty: ignore[invalid-argument-type]

    assert await client.random_post() is None


async def test_random_post_missing_file_url() -> None:
    client = BooruClient(FakeHTTP([{"id": 1}]), "https://booru.example")  # ty: ignore[invalid-argument-type]

    assert await client.random_post() is None


async def test_random_post_missing_source_and_tags() -> None:
    client = BooruClient(
        FakeHTTP([{"id": 1, "file_url": "u", "source": None, "tags": None}]),  # ty: ignore[invalid-argument-type]
        "https://booru.example",
    )

    post = await client.random_post()

    assert post is not None
    assert post.source == ""
    assert post.tags == ""
