import discord
from discord.ext import commands

from sylvie.bot.ui import components
from sylvie.bot.ui.views.base import CardView


async def reply(
    title: str,
    target: commands.Context | discord.Interaction | discord.Message,
    content: str,
    *,
    ephemeral: bool = True,
) -> None:
    view = CardView(
        components.error(
            title=title,
            description=content,
        )
    )

    if isinstance(target, discord.Interaction):
        if target.response.is_done():
            await target.followup.send(
                view=view,
                ephemeral=ephemeral,
            )
        else:
            await target.response.send_message(
                view=view,
                ephemeral=ephemeral,
            )
    elif isinstance(target, discord.Message):
        await target.reply(
            view=view,
            mention_author=False,
            allowed_mentions=discord.AllowedMentions.none(),
        )
    else:
        await target.reply(
            view=view,
            mention_author=False,
            ephemeral=ephemeral,
        )
