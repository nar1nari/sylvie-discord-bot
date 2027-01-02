from __future__ import annotations

import logging
from typing import ClassVar

import discord

log = logging.getLogger(__name__)


class AppEmoji:
    def __init__(self, fallback: str = "❔") -> None:
        self.fallback = fallback
        self.name = ""

    def __set_name__(self, owner: type, attr: str) -> None:
        self.name = attr.lower()

    def __get__(self, obj: object, owner: type[EmojiRegistry]) -> str:
        emoji = owner._loaded.get(self.name)
        return str(emoji) if emoji else self.fallback


class EmojiRegistry:
    _loaded: ClassVar[dict[str, discord.Emoji]] = {}

    @classmethod
    async def load(cls, bot: discord.Client) -> None:
        emojis = await bot.fetch_application_emojis()
        cls._loaded = {e.name.lower(): e for e in emojis}

        declared = {v.name for v in vars(cls).values() if isinstance(v, AppEmoji)}
        for name in sorted(declared - cls._loaded.keys()):
            log.warning("Custom emoji '%s' not found", name)

    @classmethod
    def get(cls, name: str, fallback: str = "❔") -> str:
        emoji = cls._loaded.get(name.lower())
        if emoji:
            return str(emoji)
        attr = getattr(cls, name.upper(), None)
        return attr if isinstance(attr, str) else fallback

    @classmethod
    def url(cls, name: str, size: int = 128) -> str | None:
        emoji = cls._loaded.get(name.lower())
        return f"{emoji.url}?size={size}" if emoji else None

    @classmethod
    def partial(cls, name: str) -> discord.PartialEmoji | None:
        emoji = cls._loaded.get(name.lower())
        return (
            discord.PartialEmoji(name=emoji.name, id=emoji.id, animated=emoji.animated)
            if emoji
            else None
        )


class Emojis(EmojiRegistry):
    PARTY = AppEmoji("🎉")
    INFO = AppEmoji("ℹ️")
    MASKS = AppEmoji("🎭")
    UTILITIES = AppEmoji("🔨")
    CHATBOT = AppEmoji("🤖")
    MUSIC = AppEmoji("🎵")
    CAKE = AppEmoji("🎂")
    LAW = AppEmoji("⚖️")
    SETTINGS = AppEmoji("⚙️")

    WARNING = AppEmoji("⚠️")
    SUCCESS = AppEmoji("✅")
    ERROR = AppEmoji("❌")

    PLAY = AppEmoji("▶️")
    REVERSE = AppEmoji("◀️")
    FORWARD = AppEmoji("⏩")
    REWIND = AppEmoji("⏪")
    SHUFFLE = AppEmoji("🔀")
    SKIP = AppEmoji("⏭️")

    HELP = AppEmoji("❔")
    CODE = AppEmoji("💻")
    SLIDER = AppEmoji("🎚️")
    NOTE = AppEmoji("📝")
    MUSIC_LIBRARY = AppEmoji("📻")
    ARROW_RIGHT = AppEmoji("➡️")
    RADIO_WAVES = AppEmoji("📡")
    MUSIC_RECORD = AppEmoji("🪩")
    AVATAR = AppEmoji("👤")
    STOPWATCH = AppEmoji("⏱️")
    CALENDAR = AppEmoji("📅")
    HOURGLASS = AppEmoji("⏳")
    BROOM = AppEmoji("🧹")
    GIFT = AppEmoji("🎁")
    DOOR_OPEN = AppEmoji("🚪")
    MUTE = AppEmoji("🔇")
    MICROPHONE = AppEmoji("🎤")

    SYLV_HAPPY = AppEmoji("😄")
    SYLV_SAD = AppEmoji("😭")
    SYLV_ANGRY = AppEmoji("😡")
    SYLV_LOVE = AppEmoji("😍")
    SYLV_HUSHED = AppEmoji("😯")
    SYLV_THINKING = AppEmoji("🤔")
    SYLV_LAUGH = AppEmoji("😂")
    SYLV_SWEAT = AppEmoji("😅")
    SYLV_LIKE = AppEmoji("👍")
