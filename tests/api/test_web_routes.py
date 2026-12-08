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
    web_dir: Path | None = None,
) -> tuple[httpx.ASGITransport, ApiConfig]:
    config = ApiConfig(
        gifs_dir=tmp_path / "gifs",
        web_dir=web_dir or tmp_path / "web",
        secret_key="",
    )
    app = create_app(config)
    app.state.config = config
    app.state.translator = translator
    app.state.gifs = FilesystemGifRepository(config.gifs_dir)

    return httpx.ASGITransport(app=app), config


async def test_web_i18n_defaults_to_english(
    tmp_path: Path,
    translator: Translator,
) -> None:
    transport, _ = _app(tmp_path, translator)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/web/i18n")

    assert response.status_code == 200
    data = response.json()
    assert data["locale"] == "en"
    assert data["available"] == ["en", "ru"]
    assert data["translations"]["hero"]["invite"] == "Add to Discord"
    assert "commands" not in data["translations"]


async def test_web_i18n_negotiates_accept_language(
    tmp_path: Path,
    translator: Translator,
) -> None:
    transport, _ = _app(tmp_path, translator)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/web/i18n", headers={"Accept-Language": "ru-RU,ru;q=0.9"}
        )

    data = response.json()
    assert data["locale"] == "ru"
    assert data["translations"]["hero"]["invite"] == "Добавить в Discord"


async def test_web_i18n_explicit_locale(
    tmp_path: Path,
    translator: Translator,
) -> None:
    transport, _ = _app(tmp_path, translator)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/web/i18n?locale=RU", headers={"Accept-Language": "en"}
        )

    assert response.json()["locale"] == "ru"


async def test_web_i18n_unknown_locale_falls_back(
    tmp_path: Path,
    translator: Translator,
) -> None:
    transport, _ = _app(tmp_path, translator)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/web/i18n?locale=fr", headers={"Accept-Language": "ru"}
        )

    assert response.json()["locale"] == "ru"


async def test_web_i18n_served_without_frontend_build(
    tmp_path: Path,
    translator: Translator,
) -> None:
    transport, config = _app(tmp_path, translator)

    assert not config.web_dir.exists()

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/web/i18n")

    assert response.status_code == 200
