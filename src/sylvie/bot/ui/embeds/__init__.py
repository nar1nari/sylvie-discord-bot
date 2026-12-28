from __future__ import annotations

import discord
from discord import Colour

from sylvie.bot.ui.emojis import Emojis

from . import birthday as birthday
from . import chatbot as chatbot
from . import help as help
from . import moderation as moderation
from . import music as music


def _base(
    color: Colour,
    title: str | None = None,
    description: str | None = None,
    **kwargs,
) -> discord.Embed:
    return discord.Embed(title=title, description=description, color=color, **kwargs)


def success(
    title: str | None = None, description: str | None = None, **kwargs
) -> discord.Embed:
    e = _base(
        Colour.brand_green(),
        f"{Emojis.SUCCESS}  {title}" if title else None,
        description,
        **kwargs,
    )
    e.set_thumbnail(url=Emojis.url("sylv_like", size=256))
    return e


def error(
    title: str | None = None, description: str | None = None, **kwargs
) -> discord.Embed:
    e = _base(
        Colour.brand_red(),
        f"{Emojis.ERROR}  {title}" if title else None,
        description,
        **kwargs,
    )
    e.set_thumbnail(url=Emojis.url("sylv_thinking", size=256))
    return e


def info(
    title: str | None = None, description: str | None = None, **kwargs
) -> discord.Embed:
    return _base(Colour.blue(), title, description, **kwargs)


def warning(
    title: str | None = None, description: str | None = None, **kwargs
) -> discord.Embed:
    e = _base(
        Colour.yellow(),
        f"{Emojis.WARNING}  {title}" if title else None,
        description,
        **kwargs,
    )
    e.set_thumbnail(url=Emojis.url("sylv_hushed", size=256))
    return e
