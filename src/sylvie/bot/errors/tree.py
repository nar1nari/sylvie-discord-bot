import logging

import discord
from discord import app_commands

log = logging.getLogger(__name__)


class SylvieTree(app_commands.CommandTree):
    async def on_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError,
    ) -> None:
        handler = getattr(self.client, "error_handler", None)

        if handler is not None:
            await handler.handle_interaction_error(interaction, error)
        else:
            log.error(
                "Unhandled interaction error",
                exc_info=(type(error), error, error.__traceback__),
            )
