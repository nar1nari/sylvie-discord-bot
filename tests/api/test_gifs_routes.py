from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import pytest

from sylvie.api.app import create_app
from sylvie.api.config import ApiConfig
from sylvie.api.gifs import FilesystemGifRepository
from sylvie.i18n.translator import Translator


def _config(tmp_path: Path, **kwargs: object) -> ApiConfig:
    return ApiConfig(
        gifs_dir=tmp_path / "gifs",
        web_dir=tmp_path / "web",
        secret_key="",
        **kwargs,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    )


def _app(tmp_path: Path, translator: Translator, **kwargs: object):
    config = _config(tmp_path, **kwargs)
    app = create_app(config)
    app.state.config = config
    app.state.translator = translator
    app.state.gifs = FilesystemGifRepository(config.gifs_dir)
    return app, config


@asynccontextmanager  # ty: ignore[deprecated]
async def _client(app) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
async def gif_app(tmp_path: Path, translator: Translator):
    app, config = _app(tmp_path, translator)
    (config.gifs_dir / "hug").mkdir(parents=True)
    (config.gifs_dir / "hug" / "a.gif").write_bytes(b"")
    (config.gifs_dir / "hug" / "b.gif").write_bytes(b"")
    (config.gifs_dir / "sleep").mkdir()
    async with _client(app) as client:
        yield client


async def test_health(gif_app: httpx.AsyncClient) -> None:
    response = await gif_app.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_list_actions(gif_app: httpx.AsyncClient) -> None:
    response = await gif_app.get("/api/v1/roleplay")

    assert response.status_code == 200
    assert response.json() == ["hug", "sleep"]


async def test_list_gifs(gif_app: httpx.AsyncClient) -> None:
    response = await gif_app.get("/api/v1/roleplay/hug")

    assert response.status_code == 200
    assert response.json() == {
        "action": "hug",
        "gifs": [
            "http://test/gifs/hug/a.gif",
            "http://test/gifs/hug/b.gif",
        ],
    }


async def test_list_gifs_public_base_url(
    tmp_path: Path, translator: Translator
) -> None:
    app, config = _app(tmp_path, translator, public_base_url="https://public.example/")
    (config.gifs_dir / "hug").mkdir(parents=True)
    (config.gifs_dir / "hug" / "a.gif").write_bytes(b"")

    async with _client(app) as client:
        response = await client.get("/api/v1/roleplay/hug")

    assert response.json()["gifs"] == ["https://public.example/gifs/hug/a.gif"]


async def test_random_gif(gif_app: httpx.AsyncClient) -> None:
    response = await gif_app.get("/api/v1/roleplay/hug/random")

    assert response.status_code == 200
    data = response.json()
    assert data["action"] == "hug"
    assert data["url"].startswith("http://test/gifs/hug/")


async def test_random_gif_not_found(gif_app: httpx.AsyncClient) -> None:
    response = await gif_app.get("/api/v1/roleplay/sleep/random")

    assert response.status_code == 404
    assert response.json()["error"]["key"] == "gif_not_found"


async def test_unknown_action(gif_app: httpx.AsyncClient) -> None:
    response = await gif_app.get("/api/v1/roleplay/unknown")

    assert response.status_code == 404
    assert response.json()["error"]["key"] == "unknown_action"
    assert response.json()["error"]["details"] == {"action": "unknown"}


async def test_locale_negotiation(gif_app: httpx.AsyncClient) -> None:
    response = await gif_app.get(
        "/api/v1/roleplay/unknown", headers={"Accept-Language": "ru"}
    )

    assert response.status_code == 404
    assert response.json()["error"]["message"] != "unknown_action"
