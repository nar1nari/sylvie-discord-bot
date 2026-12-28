from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from .crypto import EncryptedString


class Base(DeclarativeBase):
    pass


class GuildSettings(Base):
    __tablename__ = "guild_settings"

    guild_id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=False
    )

    birthday_channel_id: Mapped[int | None] = mapped_column(BigInteger, default=None)
    birthday_notifications_enabled: Mapped[bool] = mapped_column(default=False)

    ai_provider: Mapped[str | None] = mapped_column(default=None)
    ai_model: Mapped[str | None] = mapped_column(default=None)
    ai_api_key: Mapped[str | None] = mapped_column(EncryptedString, default=None)

    ai_channel_ids: Mapped[list[int]] = mapped_column(
        JSON, default=list, server_default="[]"
    )
    ai_role_ids: Mapped[list[int]] = mapped_column(
        JSON, default=list, server_default="[]"
    )

    ai_prompt_overrides: Mapped[dict[str, str]] = mapped_column(
        JSON, default=dict, server_default="{}"
    )

    warn_sequence: Mapped[int] = mapped_column(default=0, server_default="0")

    left_at: Mapped[datetime | None] = mapped_column(default=None)


class Birthday(Base):
    __tablename__ = "birthdays"

    guild_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("guild_settings.guild_id", ondelete="CASCADE"),
        primary_key=True,
        autoincrement=False,
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=False
    )

    day: Mapped[int]
    month: Mapped[int]
    year: Mapped[int | None] = mapped_column(default=None)

    last_notified_on: Mapped[date | None] = mapped_column(default=None)


class MemoryFact(Base):
    __tablename__ = "memory_facts"

    id: Mapped[int] = mapped_column(primary_key=True)
    scope_id: Mapped[int] = mapped_column(BigInteger, index=True)
    fact: Mapped[str] = mapped_column(Text)
    added_at: Mapped[datetime] = mapped_column(default=datetime.now)


class Warn(Base):
    __tablename__ = "warns"
    __table_args__ = (
        UniqueConstraint("guild_id", "warn_id", name="uq_warns_guild_id_warn_id"),
        Index("ix_warns_guild_id_user_id", "guild_id", "user_id"),
        Index("ix_warns_expires_at", "expires_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    guild_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("guild_settings.guild_id", ondelete="CASCADE"),
    )
    warn_id: Mapped[int]
    user_id: Mapped[int] = mapped_column(BigInteger)
    moderator_id: Mapped[int] = mapped_column(BigInteger)
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)
    expires_at: Mapped[datetime | None] = mapped_column(default=None)


class ScheduledUnban(Base):
    __tablename__ = "scheduled_unbans"
    __table_args__ = (Index("ix_scheduled_unbans_expires_at", "expires_at"),)

    guild_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("guild_settings.guild_id", ondelete="CASCADE"),
        primary_key=True,
        autoincrement=False,
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=False
    )
    expires_at: Mapped[datetime]
    reason: Mapped[str] = mapped_column(Text, default="")
