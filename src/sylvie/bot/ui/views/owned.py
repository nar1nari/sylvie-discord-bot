import contextlib
from typing import Any

import discord


class OwnedView(discord.ui.View):
    def __init__(self, bot, author_id, *, timeout=180):
        super().__init__(timeout=timeout)
        self.bot, self.author_id = bot, author_id
        self.message: discord.Message | None = None

    async def send(
        self, interaction: discord.Interaction, **kwargs: Any
    ) -> discord.Message:
        if interaction.response.is_done():
            self.message = await interaction.followup.send(
                view=self, wait=True, **kwargs
            )
        else:
            await interaction.response.send_message(view=self, **kwargs)
            self.message = await interaction.original_response()
        return self.message

    async def interaction_check(self, interaction) -> bool:
        return interaction.user.id == self.author_id

    async def on_timeout(self) -> None:
        if self.message:
            with contextlib.suppress(discord.HTTPException):
                await self.message.edit(view=None)
