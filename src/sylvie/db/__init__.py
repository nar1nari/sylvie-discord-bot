from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import event, inspect
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from sylvie.config import Config
from sylvie.db.models import Base, GuildSettings

from .crypto import init_crypto

session_factory = async_sessionmaker(expire_on_commit=False)

engine: AsyncEngine | None = None


async def init_db(config: Config, *, create_schema: bool = False) -> None:
    global engine

    init_crypto(config.secret_key)

    if not config.database_url:
        config.db_path.parent.mkdir(parents=True, exist_ok=True)

    engine = create_async_engine(config.sqlalchemy_url)

    if engine.dialect.name == "sqlite":

        @event.listens_for(engine.sync_engine, "connect")
        def _set_sqlite_pragmas(dbapi_conn, _):
            dbapi_conn.execute("PRAGMA foreign_keys=ON")
            dbapi_conn.execute("PRAGMA journal_mode=WAL")
            dbapi_conn.execute("PRAGMA busy_timeout=5000")

    session_factory.configure(bind=engine)

    async with engine.connect() as conn:
        has_version = await conn.run_sync(
            lambda sync_conn: inspect(sync_conn).has_table("alembic_version")
        )

    if not has_version:
        if create_schema:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        else:
            await engine.dispose()
            engine = None
            raise RuntimeError("Database schema is not initialized. ")


async def close_db() -> None:
    global engine

    if engine is not None:
        await engine.dispose()
        engine = None


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession]:
    if engine is None:
        raise RuntimeError("init_db() was not called")

    async with session_factory() as session:
        yield session


async def get_guild_settings(session: AsyncSession, guild_id: int) -> GuildSettings:
    settings = await session.get(GuildSettings, guild_id)
    if settings is None:
        settings = GuildSettings(guild_id=guild_id)
        session.add(settings)
        await session.flush()
    return settings
