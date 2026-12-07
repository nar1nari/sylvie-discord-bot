from __future__ import annotations

from urllib.parse import quote

from fastapi import APIRouter, Request

from sylvie.api.config import ApiConfig
from sylvie.api.deps import ConfigDep, GifRepositoryDep
from sylvie.api.schemas import GifList, RandomGif
from sylvie.exceptions import AppError

router = APIRouter(prefix="/roleplay", tags=["roleplay"])


def _base_url(request: Request, config: ApiConfig) -> str:
    if config.public_base_url:
        return config.public_base_url.rstrip("/")
    return str(request.base_url).rstrip("/")


def _gif_url(base_url: str, action: str, name: str) -> str:
    return f"{base_url}/gifs/{quote(action)}/{quote(name)}"


@router.get("", response_model=list[str])
async def list_actions(repository: GifRepositoryDep) -> list[str]:
    return repository.actions()


@router.get("/{action}", response_model=GifList)
async def list_gifs(
    action: str,
    request: Request,
    repository: GifRepositoryDep,
    config: ConfigDep,
) -> GifList:
    base_url = _base_url(request, config)
    gifs = [_gif_url(base_url, action, name) for name in repository.list_gifs(action)]
    return GifList(action=action, gifs=gifs)


@router.get("/{action}/random", response_model=RandomGif)
async def random_gif(
    action: str,
    request: Request,
    repository: GifRepositoryDep,
    config: ConfigDep,
) -> RandomGif:
    name = repository.random_gif(action)

    if name is None:
        raise AppError("gif_not_found", status_code=404)

    return RandomGif(
        action=action,
        url=_gif_url(_base_url(request, config), action, name),
    )
