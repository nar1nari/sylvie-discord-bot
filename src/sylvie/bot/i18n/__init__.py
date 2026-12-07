from __future__ import annotations

from typing import TYPE_CHECKING, cast

import discord
from discord.ext import commands

from sylvie.i18n.translator import normalize_locale

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


def _get_bot(
    target: commands.Context | discord.Interaction | discord.Message,
) -> Sylvie:
    if isinstance(target, commands.Context):
        return cast("Sylvie", target.bot)

    if isinstance(target, discord.Interaction):
        return cast("Sylvie", target.client)

    return cast("Sylvie", target._state._get_client())


def get_locale(
    ctx_or_interaction: commands.Context | discord.Interaction | discord.Message,
) -> str:
    if isinstance(ctx_or_interaction, commands.Context):
        if ctx_or_interaction.interaction:
            return normalize_locale(ctx_or_interaction.interaction.locale.value)

        guild = ctx_or_interaction.guild
        if guild:
            return normalize_locale(guild.preferred_locale.value)

    elif isinstance(ctx_or_interaction, discord.Interaction):
        return normalize_locale(ctx_or_interaction.locale.value)

    elif isinstance(ctx_or_interaction, discord.Message):
        guild = ctx_or_interaction.guild
        if guild:
            return normalize_locale(guild.preferred_locale.value)

    return normalize_locale(_get_bot(ctx_or_interaction).config.default_locale)
