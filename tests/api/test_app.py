from __future__ import annotations

import sqlite3
from pathlib import Path

import httpx

from sylvie import db
from sylvie.api.app import create_app
from sylvie.api.config import ApiConfig


def _config(tmp_path: Path, fernet_key: str) -> ApiConfig:
    db_path = tmp_path / "app.db"
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "CREATE TABLE alembic_version "
            "(version_num VARCHAR(32) NOT NULL PRIMARY KEY)"
        )

    return ApiConfig(
        db_path=db_path,
        secret_key=fernet_key,
        gifs_dir=tmp_path / "gifs",
        web_dir=tmp_path / "web",
        internal_token="internal-secret",
    )


async def test_app_lifespan_and_routes(tmp_path: Path, fernet_key: str) -> None:
    config = _config(tmp_path, fernet_key)
    app = create_app(config)

    async with app.router.lifespan_context(app):
        assert db.engine is not None
        assert app.state.config is config
        assert app.state.translator is not None
        assert app.state.gifs is not None

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            health = await client.get("/health")
            gifs = await client.get("/api/v1/roleplay")
            internal = await client.get(
                "/internal/health", headers={"X-Internal-Token": "internal-secret"}
            )
            denied = await client.get("/internal/health")

    assert health.json() == {"status": "ok"}
    assert gifs.json() == []
    assert internal.status_code == 200
    assert internal.json()["status"] == "ok"
    assert denied.status_code == 401
    assert db.engine is None
    assert app.state.http_client.closed is True


def test_create_app_with_cors(tmp_path: Path, fernet_key: str) -> None:
    config = ApiConfig(
        db_path=tmp_path / "app.db",
        secret_key=fernet_key,
        gifs_dir=tmp_path / "gifs",
        web_dir=tmp_path / "web",
        cors_origins=["https://example.com"],
    )

    app = create_app(config)

    assert any(
        middleware.cls.__name__ == "CORSMiddleware"  # ty: ignore[missing-attribute]
        for middleware in app.user_middleware
    )
