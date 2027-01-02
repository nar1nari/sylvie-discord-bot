from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import inspect, text

from sylvie import db
from sylvie.config import Config
from sylvie.db.models import GuildSettings


async def test_init_db_creates_schema(tmp_path: Path, fernet_key: str) -> None:
    await db.close_db()
    config = Config(db_path=tmp_path / "db.sqlite", secret_key=fernet_key)

    await db.init_db(config, create_schema=True)
    try:
        assert db.engine is not None
        async with db.engine.connect() as conn:
            tables = await conn.run_sync(
                lambda sync_conn: set(inspect(sync_conn).get_table_names())
            )
        assert {"guild_settings", "birthdays", "memory_facts"} <= tables
    finally:
        await db.close_db()


async def test_init_db_requires_migrations(tmp_path: Path, fernet_key: str) -> None:
    await db.close_db()
    config = Config(db_path=tmp_path / "empty.sqlite", secret_key=fernet_key)

    with pytest.raises(RuntimeError, match="not initialized"):
        await db.init_db(config)

    assert db.engine is None


async def test_get_session_requires_init() -> None:
    await db.close_db()

    with pytest.raises(RuntimeError, match="init_db"):
        async with db.get_session():
            pass


async def test_get_guild_settings_creates_row(db_config: Config) -> None:
    async with db.get_session() as session:
        settings = await db.get_guild_settings(session, 123)
        assert settings.guild_id == 123
        await session.commit()

    async with db.get_session() as session:
        again = await db.get_guild_settings(session, 123)
        assert again is not None
        assert again.guild_id == 123
        assert again.birthday_notifications_enabled is False
        assert again.ai_channel_ids == []
        assert again.ai_prompt_overrides == {}


async def test_ai_api_key_is_encrypted_at_rest(db_config: Config) -> None:
    async with db.session_factory.begin() as session:
        session.add(GuildSettings(guild_id=1, ai_api_key="plain-secret"))

    async with db.session_factory() as session:
        raw = await session.execute(
            text("SELECT ai_api_key FROM guild_settings WHERE guild_id = 1")
        )
        stored = raw.scalar_one()

    assert stored is not None
    assert stored != "plain-secret"

    async with db.session_factory() as session:
        settings = await session.get(GuildSettings, 1)

    assert settings is not None
    assert settings.ai_api_key == "plain-secret"
