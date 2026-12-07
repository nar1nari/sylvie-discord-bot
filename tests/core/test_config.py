from __future__ import annotations

from pathlib import Path

import pytest

from sylvie.api.config import ApiConfig, _parse_origins
from sylvie.bot.config import BotConfig
from sylvie.config import Config, _parse_guild_ids


def test_parse_guild_ids() -> None:
    assert _parse_guild_ids("1, 2,abc, ,3") == {1, 2, 3}
    assert _parse_guild_ids("") == set()
    assert _parse_guild_ids("-1,1.5") == set()


def test_sqlalchemy_url_and_is_sqlite() -> None:
    config = Config()
    assert config.sqlalchemy_url == "sqlite+aiosqlite:///data/sylvie.db"
    assert config.is_sqlite is True

    config = Config(database_url="postgresql+asyncpg://u:p@h/db")
    assert config.sqlalchemy_url == "postgresql+asyncpg://u:p@h/db"
    assert config.is_sqlite is False


def test_config_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEFAULT_LOCALE", "ru")
    monkeypatch.setenv("DB_PATH", "/tmp/x.db")
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("SECRET_KEY", "secret")

    config = Config.from_env()

    assert config.default_locale == "ru"
    assert config.db_path == Path("/tmp/x.db")
    assert config.database_url is None
    assert config.secret_key == "secret"
    assert "secret" not in repr(config)


def test_config_from_env_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@h/db")
    monkeypatch.delenv("DB_PATH", raising=False)

    config = Config.from_env()

    assert config.database_url == "postgresql+asyncpg://u:p@h/db"
    assert config.sqlalchemy_url == "postgresql+asyncpg://u:p@h/db"


def test_bot_config_requires_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("BOT_TOKEN", raising=False)

    with pytest.raises(RuntimeError, match="BOT_TOKEN"):
        BotConfig.from_env()


def test_bot_config_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", "token")
    monkeypatch.setenv("PREFIX", "s.")
    monkeypatch.setenv("DEV_GUILD_IDS", "1,2")
    monkeypatch.setenv("R34_USER_ID", "u")
    monkeypatch.setenv("R34_API_KEY", "k")
    monkeypatch.setenv("API_BASE_URL", "https://example.com/")
    monkeypatch.setenv("INTERNAL_HOST", "0.0.0.0")
    monkeypatch.setenv("INTERNAL_PORT", "9000")
    monkeypatch.setenv("INTERNAL_TOKEN", "t")

    config = BotConfig.from_env()

    assert config.token == "token"
    assert config.prefix == "s."
    assert config.dev_guild_ids == {1, 2}
    assert config.r34_user_id == "u"
    assert config.r34_api_key == "k"
    assert config.api_base_url == "https://example.com"
    assert config.internal_host == "0.0.0.0"
    assert config.internal_port == 9000
    assert config.internal_token == "t"


def test_parse_origins() -> None:
    assert _parse_origins(" https://a.com,https://b.com , ") == [
        "https://a.com",
        "https://b.com",
    ]
    assert _parse_origins("") == []


def test_api_config_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://public.example/")
    monkeypatch.setenv("BOT_INTERNAL_URL", "http://127.0.0.1:8081/")
    monkeypatch.setenv("API_HOST", "127.0.0.1")
    monkeypatch.setenv("API_PORT", "9001")
    monkeypatch.setenv("CORS_ORIGINS", "https://a.com")
    monkeypatch.setenv("GIFS_DIR", "/tmp/gifs")
    monkeypatch.setenv("INTERNAL_TOKEN", "secret")

    config = ApiConfig.from_env()

    assert config.public_base_url == "https://public.example"
    assert config.bot_internal_url == "http://127.0.0.1:8081"
    assert config.host == "127.0.0.1"
    assert config.port == 9001
    assert config.cors_origins == ["https://a.com"]
    assert config.gifs_dir == Path("/tmp/gifs")
    assert config.internal_token == "secret"
