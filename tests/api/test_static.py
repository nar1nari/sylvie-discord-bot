from __future__ import annotations

from pathlib import Path

import httpx

from sylvie.api.app import create_app
from sylvie.api.config import ApiConfig
from sylvie.api.gifs import FilesystemGifRepository
from sylvie.i18n.translator import Translator


def _app(
    tmp_path: Path,
    translator: Translator,
    web_dir: Path,
) -> httpx.ASGITransport:
    config = ApiConfig(
        gifs_dir=tmp_path / "gifs",
        web_dir=web_dir,
        secret_key="",
    )
    app = create_app(config)
    app.state.config = config
    app.state.translator = translator
    app.state.gifs = FilesystemGifRepository(config.gifs_dir)

    return httpx.ASGITransport(app=app)


def _build_web_dir(tmp_path: Path) -> Path:
    web_dir = tmp_path / "web"
    (web_dir / "assets").mkdir(parents=True)
    (web_dir / "index.html").write_text(
        "<!doctype html><title>Test frontend</title>",
        encoding="utf-8",
    )
    (web_dir / "assets" / "app.js").write_text("console.log('ok')", encoding="utf-8")

    return web_dir


async def test_serves_frontend_root(
    tmp_path: Path,
    translator: Translator,
) -> None:
    web_dir = _build_web_dir(tmp_path)
    transport = _app(tmp_path, translator, web_dir)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/", headers={"Accept": "text/html"})

    assert response.status_code == 200
    assert "Test frontend" in response.text


async def test_spa_fallback_for_client_routes(
    tmp_path: Path,
    translator: Translator,
) -> None:
    web_dir = _build_web_dir(tmp_path)
    transport = _app(tmp_path, translator, web_dir)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/privacy", headers={"Accept": "text/html"})

    assert response.status_code == 200
    assert "Test frontend" in response.text


async def test_client_routes_served_without_html_accept(
    tmp_path: Path,
    translator: Translator,
) -> None:
    web_dir = _build_web_dir(tmp_path)
    transport = _app(tmp_path, translator, web_dir)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        responses = {
            "/": await client.get("/"),
            "/privacy": await client.get("/privacy"),
            "/privacy/": await client.get("/privacy/"),
            "/terms": await client.get("/terms"),
            "/terms/": await client.get("/terms/"),
        }

    for path, response in responses.items():
        assert response.status_code == 200, path
        assert "Test frontend" in response.text, path
        assert response.headers["content-type"].startswith("text/html"), path


async def test_client_route_head_without_html_accept(
    tmp_path: Path,
    translator: Translator,
) -> None:
    web_dir = _build_web_dir(tmp_path)
    transport = _app(tmp_path, translator, web_dir)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.head("/terms")

    assert response.status_code == 200
    assert response.content == b""


async def test_serves_static_asset(
    tmp_path: Path,
    translator: Translator,
) -> None:
    web_dir = _build_web_dir(tmp_path)
    transport = _app(tmp_path, translator, web_dir)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/assets/app.js")

    assert response.status_code == 200
    assert response.text == "console.log('ok')"


async def test_missing_asset_is_404(
    tmp_path: Path,
    translator: Translator,
) -> None:
    web_dir = _build_web_dir(tmp_path)
    transport = _app(tmp_path, translator, web_dir)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/assets/missing.js")

    assert response.status_code == 404


async def test_api_routes_take_priority(
    tmp_path: Path,
    translator: Translator,
) -> None:
    web_dir = _build_web_dir(tmp_path)
    transport = _app(tmp_path, translator, web_dir)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        health = await client.get("/health")
        roleplay = await client.get("/api/v1/roleplay")
        internal = await client.get("/internal/health")

    assert health.json() == {"status": "ok"}
    assert roleplay.json() == []
    assert internal.status_code == 401


async def test_frontend_not_mounted_without_build(
    tmp_path: Path,
    translator: Translator,
) -> None:
    transport = _app(tmp_path, translator, tmp_path / "missing-web")

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/", headers={"Accept": "text/html"})

    assert response.status_code == 404
