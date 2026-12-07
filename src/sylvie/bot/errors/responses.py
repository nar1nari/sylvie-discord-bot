import discord
from discord.ext import commands

from sylvie.bot.ui import embeds


async def reply(
    title: str,
    target: commands.Context | discord.Interaction | discord.Message,
    content: str,
    *,
    ephemeral: bool = True,
) -> None:
    embed = embeds.error(
        title=title,
        description=content,
    )

    if isinstance(target, discord.Interaction):
        if target.response.is_done():
            await target.followup.send(
                embed=embed,
                ephemeral=ephemeral,
            )
        else:
            await target.response.send_message(
                embed=embed,
                ephemeral=ephemeral,
            )
    elif isinstance(target, discord.Message):
        await target.reply(
            embed=embed,
            mention_author=False,
            allowed_mentions=discord.AllowedMentions.none(),
        )
    else:
        await target.reply(
            embed=embed,
            mention_author=False,
            ephemeral=ephemeral,
        )
