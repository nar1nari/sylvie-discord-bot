from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from sylvie.bot.config import BotConfig
from sylvie.bot.internal.app import create_internal_app
from sylvie.i18n.translator import Translator
from tests.fakes import FakeBot


def _app(translator: Translator, token: str) -> FastAPI:
    bot = FakeBot(translator, BotConfig(token="discord", internal_token=token))
    return create_internal_app(bot)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]


@asynccontextmanager  # ty: ignore[deprecated]
async def _client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def test_internal_health_ok(translator: Translator) -> None:
    async with _client(_app(translator, "secret")) as client:
        response = await client.get(
            "/internal/health", headers={"X-Internal-Token": "secret"}
        )

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "user_id": "999"}


async def test_internal_health_missing_token(translator: Translator) -> None:
    async with _client(_app(translator, "secret")) as client:
        response = await client.get("/internal/health")

    assert response.status_code == 401
    assert response.json()["error"]["key"] == "unauthorized"


async def test_internal_health_wrong_token(translator: Translator) -> None:
    async with _client(_app(translator, "secret")) as client:
        response = await client.get(
            "/internal/health", headers={"X-Internal-Token": "wrong"}
        )

    assert response.status_code == 401


async def test_internal_health_disabled(translator: Translator) -> None:
    async with _client(_app(translator, "")) as client:
        response = await client.get(
            "/internal/health", headers={"X-Internal-Token": ""}
        )

    assert response.status_code == 401
