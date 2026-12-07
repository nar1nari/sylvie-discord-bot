from __future__ import annotations

from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context
from sylvie.config import Config
from sylvie.db.models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

app_config = Config.from_env()

if not app_config.database_url:
    app_config.db_path.parent.mkdir(parents=True, exist_ok=True)

_SYNC_DRIVERS = {
    "sqlite+aiosqlite": "sqlite",
    "postgresql+asyncpg": "postgresql",
    "mysql+aiomysql": "mysql",
}


def _sync_url(url: str) -> str:
    for async_driver, sync_driver in _SYNC_DRIVERS.items():
        if url.startswith(f"{async_driver}:"):
            return url.replace(async_driver, sync_driver, 1)
    return url


config.set_main_option(
    "sqlalchemy.url",
    _sync_url(app_config.sqlalchemy_url).replace("%", "%%"),
)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=app_config.is_sqlite,
        compare_type=False,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=app_config.is_sqlite,
            compare_type=False,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
