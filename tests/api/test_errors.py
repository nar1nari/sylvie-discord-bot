from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
import pytest
from fastapi import FastAPI, HTTPException

from sylvie.api.config import ApiConfig
from sylvie.api.errors import install_error_handlers
from sylvie.exceptions import AppError
from sylvie.i18n.translator import Translator


def _app(translator: Translator) -> FastAPI:
    app = FastAPI()
    app.state.translator = translator
    app.state.config = ApiConfig(default_locale="en")
    install_error_handlers(app)

    @app.get("/app-error")
    async def app_error() -> None:
        raise AppError("unauthorized", status_code=401)

    @app.get("/validation")
    async def validation(q: int) -> dict[str, int]:
        return {"q": q}

    @app.get("/http-error")
    async def http_error() -> None:
        raise HTTPException(status_code=404)

    @app.get("/unexpected")
    async def unexpected() -> None:
        raise ValueError("boom")

    return app


@asynccontextmanager  # ty: ignore[deprecated]
async def _client(
    app: FastAPI, *, raise_app_exceptions: bool = True
) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=raise_app_exceptions)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def app(translator: Translator) -> FastAPI:
    return _app(translator)


async def test_app_error(app: FastAPI) -> None:
    async with _client(app) as client:
        response = await client.get("/app-error")

    assert response.status_code == 401
    body = response.json()["error"]
    assert body["key"] == "unauthorized"
    assert body["details"] == {}


async def test_app_error_locale(app: FastAPI) -> None:
    async with _client(app) as client:
        en = await client.get("/app-error", headers={"Accept-Language": "en"})
        ru = await client.get("/app-error", headers={"Accept-Language": "ru"})

    assert en.json()["error"]["message"] != ru.json()["error"]["message"]


async def test_validation_error(app: FastAPI) -> None:
    async with _client(app) as client:
        response = await client.get("/validation", params={"q": "bad"})

    assert response.status_code == 422
    body = response.json()["error"]
    assert body["key"] == "validation_failed"
    assert body["details"]["errors"][0]["type"]
    assert isinstance(body["details"]["errors"][0]["loc"], list)


async def test_http_error(app: FastAPI) -> None:
    async with _client(app) as client:
        response = await client.get("/http-error")

    assert response.status_code == 404
    assert response.json()["error"]["key"] == "http_not_found"


async def test_method_not_allowed(app: FastAPI) -> None:
    async with _client(app) as client:
        response = await client.post("/validation")

    assert response.status_code == 405
    assert response.json()["error"]["key"] == "http_method_not_allowed"


async def test_unexpected_error(app: FastAPI) -> None:
    async with _client(app, raise_app_exceptions=False) as client:
        response = await client.get("/unexpected")

    assert response.status_code == 500
    assert response.json()["error"]["key"] == "unexpected"
