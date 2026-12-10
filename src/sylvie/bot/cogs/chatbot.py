from __future__ import annotations

from math import ceil
from typing import TYPE_CHECKING, Any

import discord
from discord import app_commands
from discord.ext import commands

from sylvie import db
from sylvie.ai import prompts
from sylvie.ai.agent import Agent
from sylvie.ai.attachments import attachment_to_part
from sylvie.ai.client import AIError
from sylvie.ai.memory import MemoryStore, create_remember_tool
from sylvie.ai.providers import AIConfig
from sylvie.bot.i18n import get_locale
from sylvie.bot.i18n.loc_command import loc_command, loc_hybrid_command
from sylvie.bot.ui import embeds
from sylvie.bot.ui.views.paginator import PaginatorView
from sylvie.db.models import GuildSettings
from sylvie.exceptions import AppError

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


DEFAULT_SYSTEM_PROMPT = prompts.render_prompt()


def _text(text: str) -> dict[str, Any]:
    return {"type": "text", "text": text}


MAX_MESSAGE_LENGTH = 2000


def _split_message(text: str, limit: int = MAX_MESSAGE_LENGTH) -> list[str]:
    chunks: list[str] = []

    while len(text) > limit:
        cut = text.rfind("\n", 0, limit + 1)
        if cut <= 0:
            cut = text.rfind(" ", 0, limit + 1)
        if cut <= 0:
            cut = limit

        chunk = text[:cut].rstrip()
        if chunk:
            chunks.append(chunk)
        text = text[cut:].lstrip()

    if text:
        chunks.append(text)

    return chunks


class Chatbot(commands.Cog):
    def __init__(self, bot: Sylvie) -> None:
        self.bot = bot
        self.store = MemoryStore()
        self.agent = Agent(
            system_prompt=DEFAULT_SYSTEM_PROMPT,
            tools=[create_remember_tool(self.store)],
            memory_provider=self.store.get_prompt_block,
            memory_anchor="<task>",
        )

    async def _get_settings(self, guild_id: int) -> GuildSettings | None:
        async with db.session_factory() as session:
            return await session.get(GuildSettings, guild_id)

    @staticmethod
    def _system_prompt(settings: GuildSettings | None) -> str:
        overrides = settings.ai_prompt_overrides if settings is not None else None
        return prompts.render_prompt(overrides)

    @staticmethod
    def _config_from(s: GuildSettings | None) -> AIConfig | None:
        if s is None or not (s.ai_provider and s.ai_model and s.ai_api_key):
            return None
        return AIConfig(s.ai_provider, s.ai_model, s.ai_api_key)

    @staticmethod
    def _is_allowed(
        s: GuildSettings, channel, author: discord.User | discord.Member
    ) -> bool:
        if not isinstance(author, discord.Member):
            return False

        channel_ids = {channel.id, getattr(channel, "parent_id", None)}
        if s.ai_channel_ids and not channel_ids & set(s.ai_channel_ids):
            return False
        return not (
            s.ai_role_ids and not {r.id for r in author.roles} & set(s.ai_role_ids)
        )

    async def _require_ai_access(
        self,
        guild_id: int,
        channel: Any,
        author: discord.User | discord.Member,
    ) -> None:
        settings = await self._get_settings(guild_id)
        if (
            settings is None
            or channel is None
            or not self._is_allowed(settings, channel, author)
        ):
            raise AppError("ai_not_allowed")

    async def _chat(
        self, ctx_or_msg, config: AIConfig, prompt, system_prompt: str
    ) -> str:
        session_id = self._build_session_id(ctx_or_msg.guild, ctx_or_msg.channel)
        try:
            return await self.agent.chat(
                session_id, config, prompt, system_prompt=system_prompt
            )
        except AIError as e:
            raise AppError(e.code) from e

    async def _send_response(
        self,
        target: discord.Message | commands.Context,
        text: str,
        locale: str,
    ) -> None:
        text = text.strip()
        if not text:
            text = self.bot.t("commands.ask.empty_response", locale=locale)

        for index, chunk in enumerate(_split_message(text)):
            if index == 0:
                await target.reply(
                    chunk,
                    mention_author=False,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
            else:
                await target.channel.send(
                    chunk,
                    allowed_mentions=discord.AllowedMentions.none(),
                )

    async def _attachment_parts(
        self, attachments: list[discord.Attachment]
    ) -> list[dict[str, Any]]:
        parts = []
        for attachment in attachments:
            part = await attachment_to_part(attachment)
            if part is None:
                parts.append(_text(f"[Failed Attachment: {attachment.url}]"))
            else:
                parts.append(_text(f"[Attachment: {attachment.url}]"))
                parts.append(part)
        return parts

    async def _build_prompt(
        self,
        author: discord.Member | discord.User,
        time: str,
        text: str,
        attachments: list[discord.Attachment],
        referenced: discord.Message | None = None,
    ) -> str | list[dict[str, Any]]:
        parts: list[dict[str, Any]] = []

        if referenced is not None:
            ref_time = referenced.created_at.strftime("%Y-%m-%d %H:%M:%S")
            parts.append(
                _text(
                    f"REPLY_TO: [{ref_time}]"
                    f"<{referenced.author.display_name}:{referenced.author.id}>: "
                    f"{referenced.content}"
                )
            )
            parts += await self._attachment_parts(referenced.attachments)

        parts.append(_text(f"[{time}]<{author.display_name}:{author.id}>: {text}"))
        parts += await self._attachment_parts(attachments)

        if all(p["type"] == "text" for p in parts):
            return "\n".join(p["text"] for p in parts)
        return parts

    @staticmethod
    def _build_session_id(guild: discord.Guild, channel) -> str:
        return f"{guild.id}:{channel.id}"

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.guild is None or message.author.bot:
            return
        if (await self.bot.get_context(message)).valid:
            return

        ref = message.reference.resolved if message.reference else None
        if not isinstance(ref, discord.Message):
            ref = None

        content = message.content.lower()
        if not (
            "сильви" in content
            or "sylvie" in content
            or (ref is not None and ref.author == self.bot.user)
        ):
            return

        settings = await self._get_settings(message.guild.id)
        config = self._config_from(settings)
        if settings is None or config is None:
            return
        if not self._is_allowed(settings, message.channel, message.author):
            return

        locale = get_locale(message)

        try:
            prompt = await self._build_prompt(
                message.author,
                message.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                message.content,
                message.attachments,
                ref,
            )

            async with message.channel.typing():
                response = await self._chat(
                    message, config, prompt, self._system_prompt(settings)
                )
        except AppError as error:
            await self.bot.error_handler.handle(message, error)
            return

        await self._send_response(message, response, locale)

    @loc_hybrid_command()
    @commands.guild_only()
    async def ask(self, ctx: commands.Context, *, query: str = "") -> None:
        assert ctx.guild is not None
        await ctx.defer()

        settings = await self._get_settings(ctx.guild.id)
        config = self._config_from(settings)
        if settings is None or config is None:
            raise AppError("ai_not_configured")
        if not self._is_allowed(settings, ctx.channel, ctx.author):
            raise AppError("ai_not_allowed")

        locale = get_locale(ctx)

        ref = ctx.message.reference.resolved if ctx.message.reference else None
        if not isinstance(ref, discord.Message):
            ref = None

        prompt = await self._build_prompt(
            ctx.author,
            ctx.message.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            query,
            ctx.message.attachments,
            ref,
        )

        async with ctx.typing():
            response = await self._chat(
                ctx, config, prompt, self._system_prompt(settings)
            )

        await self._send_response(ctx, response, locale)

    @loc_command()
    @app_commands.guild_only()
    async def memory(
        self, interaction: discord.Interaction, *, fact_id: int | None = None
    ) -> Any:
        assert interaction.guild is not None
        await interaction.response.defer(ephemeral=True)
        await self._require_ai_access(
            interaction.guild.id, interaction.channel, interaction.user
        )

        session_id = self._build_session_id(interaction.guild, interaction.channel)
        facts = await self.store.load(session_id)
        locale = get_locale(interaction)

        if fact_id is not None:
            if fact_id < 1 or fact_id > len(facts):
                raise AppError("fact_not_found", fact_id=fact_id, facts=len(facts))
            return await interaction.followup.send(
                embed=embeds.chatbot.memory_fact(
                    fact_id, facts[fact_id - 1], self.bot, locale
                ),
                ephemeral=True,
            )

        if not facts:
            return await interaction.followup.send(
                embed=embeds.info(
                    self.bot.t("commands.memory.empty", locale),
                    self.bot.t("commands.memory.empty_desc", locale),
                ),
                ephemeral=True,
            )

        per_page = 10
        pages_count = ceil(len(facts) / per_page)
        pages = [
            embeds.chatbot.memory_list(
                facts, page, pages_count, per_page, self.bot, locale
            )
            for page in range(pages_count)
        ]

        if pages_count == 1:
            return await interaction.followup.send(embed=pages[0], ephemeral=True)

        view = PaginatorView(self.bot, pages, author_id=interaction.user.id)
        await interaction.followup.send(embed=pages[0], view=view, ephemeral=True)
        view.message = await interaction.original_response()

    @loc_command()
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.checks.has_permissions(manage_messages=True)
    async def forget(self, interaction: discord.Interaction, *, fact_ids: str) -> None:
        assert interaction.guild is not None
        await self._require_ai_access(
            interaction.guild.id, interaction.channel, interaction.user
        )

        locale = get_locale(interaction)
        session_id = self._build_session_id(interaction.guild, interaction.channel)

        try:
            ids = [int(x) for x in fact_ids.split()]
        except ValueError:
            raise AppError("facts_wrong_format")

        if not ids:
            raise AppError("facts_wrong_format")

        removed, invalid_ids = await self.store.forget_by_ids(session_id, ids)

        if not removed:
            raise AppError(
                "facts_dont_exist", invalid_ids=", ".join(map(str, invalid_ids))
            )

        description = self.bot.t(
            "commands.forget.removed", locale, removed=len(removed)
        )
        if invalid_ids:
            description += self.bot.t(
                "commands.forget.not_found",
                locale,
                invalid_ids=", ".join(map(str, invalid_ids)),
            )

        await interaction.response.send_message(
            embed=embeds.info(self.bot.t("commands.forget.title", locale), description),
            ephemeral=True,
        )


async def setup(bot: Sylvie) -> None:
    await bot.add_cog(Chatbot(bot))
