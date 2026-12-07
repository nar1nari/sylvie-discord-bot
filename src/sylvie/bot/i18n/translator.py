from __future__ import annotations

import discord
from discord import app_commands

from sylvie.i18n.translator import Translator


class DiscordTranslator(app_commands.Translator):
    def __init__(self, translator: Translator) -> None:
        self.translator = translator

    async def translate(
        self,
        string: app_commands.locale_str,
        locale: discord.Locale,
        context: app_commands.TranslationContext,
    ) -> str | None:
        key = string.extras.get("key", string.message)
        default = string.extras.get("default")

        translated = self.translator.translate(
            key,
            locale.value,
            default=default,
        )

        if translated == (default if default is not None else key):
            return None

        return translated
