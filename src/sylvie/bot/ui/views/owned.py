import contextlib

import discord


class OwnedView(discord.ui.View):
    def __init__(self, bot, author_id, *, timeout=180):
        super().__init__(timeout=timeout)
        self.bot, self.author_id = bot, author_id
        self.message: discord.Message | None = None

    async def interaction_check(self, interaction) -> bool:
        return interaction.user.id == self.author_id

    async def on_timeout(self) -> None:
        if self.message:
            with contextlib.suppress(discord.HTTPException):
                await self.message.edit(view=None)
