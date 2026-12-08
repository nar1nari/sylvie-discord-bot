from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from sylvie.api.config import ApiConfig
from sylvie.api.errors import install_error_handlers
from sylvie.api.gifs import FilesystemGifRepository
from sylvie.api.routes import gifs, health, internal, web
from sylvie.db import close_db, init_db
from sylvie.http import HTTPClient
from sylvie.i18n import instance as catalog
from sylvie.i18n.translator import Translator


def create_app(config: ApiConfig | None = None) -> FastAPI:
    config = config or ApiConfig.from_env()
    config.gifs_dir.mkdir(parents=True, exist_ok=True)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        app.state.config = config
        app.state.translator = Translator(
            catalog.initialize(),
            default_locale=config.default_locale,
        )
        app.state.http_client = HTTPClient(timeout=10)
        app.state.gifs = FilesystemGifRepository(config.gifs_dir)

        await init_db(config)

        try:
            yield
        finally:
            await app.state.http_client.close()
            await close_db()

    app = FastAPI(
        title="Sylvie API",
        version="0.1.0",
        lifespan=lifespan,
    )

    if config.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=config.cors_origins,
            allow_methods=["GET"],
            allow_headers=["*"],
        )

    install_error_handlers(app)

    app.include_router(health.router)
    app.include_router(gifs.router, prefix="/api/v1")
    app.include_router(web.router, prefix="/api/v1")
    app.include_router(internal.router, prefix="/internal")

    app.mount("/gifs", StaticFiles(directory=config.gifs_dir), name="gifs")

    if config.web_dir.is_dir():
        app.frontend(
            "/",
            directory=config.web_dir,
            fallback="index.html",
            check_dir=False,
        )

    return app
