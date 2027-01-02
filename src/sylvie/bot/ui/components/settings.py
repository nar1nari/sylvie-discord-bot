from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from sylvie.bot.ui.emojis import Emojis

from .card import Card
from .semantic import success

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


def ai_model_saved_card(
    bot: Sylvie,
    provider_label: str,
    model: str,
    locale: str | None,
) -> Card:
    lines = [
        f"{Emojis.SETTINGS} "
        + bot.t(
            "commands.settings.ai.model.provider_line",
            locale=locale,
            provider=provider_label,
        ),
        f"{Emojis.CHATBOT} "
        + bot.t(
            "commands.settings.ai.model.model_line",
            locale=locale,
            model=model,
        ),
        f"{Emojis.INFO} "
        + bot.t(
            "commands.settings.ai.model.api_key_line",
            locale=locale,
            status=bot.t("commands.settings.ai.model.api_key_saved", locale=locale),
        ),
    ]
    return success(
        title=bot.t("commands.settings.ai.model.saved_title", locale=locale),
        description="\n".join(lines),
    )


def birthday_saved_card(
    bot: Sylvie,
    enabled: bool,
    channel_id: int | None,
    locale: str | None,
) -> Card:
    status = bot.t(
        f"commands.settings.birthday.{'on' if enabled else 'off'}",
        locale=locale,
    )
    channel = (
        f"<#{channel_id}>"
        if channel_id is not None
        else bot.t("commands.settings.birthday.channel_none", locale=locale)
    )
    lines = [
        f"{Emojis.CAKE} "
        + bot.t(
            "commands.settings.birthday.notifications_line",
            locale=locale,
            value=status,
        ),
        f"{Emojis.RADIO_WAVES} "
        + bot.t(
            "commands.settings.birthday.channel_line",
            locale=locale,
            channel=channel,
        ),
    ]
    return success(
        title=bot.t("commands.settings.birthday.saved_title", locale=locale),
        description="\n".join(lines),
    )


def ai_reset_card(bot: Sylvie, locale: str | None) -> Card:
    return success(
        title=bot.t("commands.settings.ai.reset.title", locale=locale),
        description=f"{Emojis.BROOM} "
        + bot.t("commands.settings.ai.reset.desc", locale=locale),
    )


def ai_customize_saved_card(
    bot: Sylvie,
    customized: Sequence[str],
    total: int,
    locale: str | None,
) -> Card:
    count = len(customized)
    lines = [
        f"{Emojis.NOTE} "
        + bot.t("commands.settings.ai.customize.saved_desc", locale=locale),
        f"{Emojis.SLIDER} "
        + bot.t(
            "commands.settings.ai.customize.blocks_count",
            locale=locale,
            count=count,
            total=total,
        ),
    ]
    if customized:
        names = ", ".join(
            bot.t(f"commands.settings.ai.customize.blocks.{name}", locale=locale)
            for name in customized
        )
        lines.append(names)
    else:
        lines.append(bot.t("commands.settings.ai.customize.no_changes", locale=locale))
    return success(
        title=bot.t("commands.settings.ai.customize.saved_title", locale=locale),
        description="\n".join(lines),
    )
