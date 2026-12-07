import logging
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

from sylvie.bot.errors import responses
from sylvie.bot.errors.rules import convert_error
from sylvie.bot.i18n import get_locale
from sylvie.exceptions import AppError
from sylvie.i18n.errors import format_app_error

log = logging.getLogger(__name__)

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


def unwrap_error(error: Exception) -> Exception:
    while original := getattr(error, "original", None):
        error = original

    return error


class GlobalErrorHandler:
    def __init__(self, bot: Sylvie) -> None:
        self.bot = bot

    def _translate(self, error: AppError, locale: str) -> str:
        return format_app_error(self.bot.translator, error, locale)

    async def handle(
        self,
        target: commands.Context | discord.Interaction | discord.Message,
        error: Exception,
    ) -> None:
        error = unwrap_error(error)
        title = self.bot.t("errors.title", get_locale(target))

        if isinstance(error, commands.CommandNotFound):
            return

        app_error = convert_error(error)

        locale = get_locale(target)

        if app_error is not None:
            message = self._translate(app_error, locale)
            await responses.reply(title, target, message)
            return

        await self._unhandled(target, error, locale)

    async def _unhandled(
        self,
        target: commands.Context | discord.Interaction | discord.Message,
        error: Exception,
        locale: str,
    ) -> None:
        title = self.bot.t("errors.title", get_locale(target))
        log.error(
            "Unhandled error in command %s",
            getattr(target, "command", None),
            exc_info=(type(error), error, error.__traceback__),
        )

        message = self.bot.t(
            "errors.unexpected",
            locale,
        )

        await responses.reply(title, target, message)

    async def handle_context_error(
        self,
        ctx: commands.Context,
        error: commands.CommandError,
    ) -> None:
        await self.handle(ctx, error)

    async def handle_interaction_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError,
    ) -> None:
        await self.handle(interaction, error)
