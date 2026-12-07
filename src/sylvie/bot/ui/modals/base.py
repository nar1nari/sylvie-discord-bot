import discord


class BaseModal(discord.ui.Modal):
    async def on_error(
        self, interaction: discord.Interaction, error: Exception
    ) -> None:
        handler = getattr(interaction.client, "error_handler", None)
        if handler is not None:
            await handler.handle(interaction, error)
        else:
            await super().on_error(interaction, error)
