import asyncio
import logging
from pathlib import Path

import discord
import uvicorn
from discord.ext import commands

from sylvie.bot.config import BotConfig
from sylvie.bot.errors.handler import GlobalErrorHandler
from sylvie.bot.errors.tree import SylvieTree
from sylvie.bot.i18n.translator import DiscordTranslator
from sylvie.bot.internal import start_internal_server, stop_internal_server
from sylvie.bot.ui.emojis import Emojis
from sylvie.db import close_db
from sylvie.http import HTTPClient
from sylvie.i18n import instance as catalog
from sylvie.i18n.translator import Translator
from sylvie.version import get_version

log = logging.getLogger(__name__)

COGS_DIR = Path(__file__).parent / "cogs"


class Sylvie(commands.Bot):
    def __init__(self, config: BotConfig) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True

        super().__init__(
            command_prefix=commands.when_mentioned_or(config.prefix),
            intents=intents,
            help_command=None,
            strip_after_prefix=True,
            case_insensitive=True,
            tree_cls=SylvieTree,
        )

        self.config = config
        self.version = get_version()
        self._internal: tuple[uvicorn.Server, asyncio.Task[None]] | None = None

    async def setup_hook(self) -> None:
        self.catalog = catalog.initialize()
        self.translator = Translator(
            self.catalog,
            default_locale=self.config.default_locale,
        )
        self.http_client = HTTPClient(timeout=10)
        await Emojis.load(self)
        self.error_handler = GlobalErrorHandler(self)
        self._internal = await start_internal_server(self)

        await self.tree.set_translator(DiscordTranslator(self.translator))
        await self._load_cogs()
        await self._sync_commands()

    async def close(self) -> None:
        if self._internal is not None:
            await stop_internal_server(*self._internal)
            self._internal = None

        if hasattr(self, "http_client"):
            await self.http_client.close()

        await close_db()

        await super().close()

    async def _load_cogs(self) -> None:
        for path in sorted(COGS_DIR.glob("*.py")):
            if path.stem.startswith("_"):
                continue
            ext = f"sylvie.bot.cogs.{path.stem}"
            try:
                await self.load_extension(ext)
                log.info("Loaded cog: %s", ext)
            except Exception:
                log.exception("Failed to load %s", ext)

    async def _sync_commands(self) -> None:
        if self.config.dev_guild_ids:
            for guild_id in self.config.dev_guild_ids:
                guild = discord.Object(id=guild_id)
                self.tree.copy_global_to(guild=guild)
                synced = await self.tree.sync(guild=guild)
                log.info("Synced %d commands to dev guild %d", len(synced), guild_id)
            self.tree.clear_commands(guild=None)
            await self.tree.sync()
        else:
            synced = await self.tree.sync()
            log.info("Synced %d commands globally", len(synced))

    async def on_ready(self) -> None:
        assert self.user is not None
        log.info("Logged in as %s (ID: %s)", self.user, self.user.id)
        log.info("discord.py version: %s", discord.__version__)
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="/help",
            )
        )

    async def on_command_error(
        self, ctx: commands.Context, error: commands.CommandError
    ) -> None:
        await self.error_handler.handle_context_error(ctx, error)

    def t(
        self,
        key: str,
        locale: str | None = None,
        *,
        default: str | None = None,
        **kwargs,
    ) -> str:
        return self.translator.translate(
            key,
            locale or self.config.default_locale,
            default=default,
            **kwargs,
        )
