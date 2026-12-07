from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from sylvie.api.config import ApiConfig
from sylvie.api.gifs import FilesystemGifRepository
from sylvie.db import get_session
from sylvie.i18n.locale import negotiate_locale
from sylvie.i18n.translator import Translator


def get_config(request: Request) -> ApiConfig:
    return request.app.state.config


def get_translator(request: Request) -> Translator:
    return request.app.state.translator


def get_gif_repository(request: Request) -> FilesystemGifRepository:
    return request.app.state.gifs


ConfigDep = Annotated[ApiConfig, Depends(get_config)]
TranslatorDep = Annotated[Translator, Depends(get_translator)]
GifRepositoryDep = Annotated[FilesystemGifRepository, Depends(get_gif_repository)]


def get_locale(
    request: Request,
    translator: TranslatorDep,
    config: ConfigDep,
) -> str:
    return negotiate_locale(
        request.headers.get("accept-language"),
        translator.available_locales(),
        config.default_locale,
    )


async def get_db() -> AsyncGenerator[AsyncSession]:
    async with get_session() as session:
        yield session
