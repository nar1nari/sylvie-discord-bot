from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any

import pytest
from cryptography.fernet import Fernet

from sylvie import db
from sylvie.config import Config
from sylvie.i18n import instance
from sylvie.i18n.catalog import Catalog
from sylvie.i18n.translator import Translator
from tests.fakes import FakeBot, FakeResponse, FakeSession

instance.initialize()


@pytest.fixture(autouse=True)
def _disable_dotenv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sylvie.config.load_dotenv", lambda *a, **k: False)
    monkeypatch.setattr("sylvie.api.config.load_dotenv", lambda *a, **k: False)
    monkeypatch.setattr("sylvie.bot.config.load_dotenv", lambda *a, **k: False)


@pytest.fixture
def fernet_key() -> str:
    return Fernet.generate_key().decode()


@pytest.fixture
async def db_config(
    tmp_path: Path,
    fernet_key: str,
) -> AsyncIterator[Config]:
    config = Config(db_path=tmp_path / "test.db", secret_key=fernet_key)
    await db.init_db(config, create_schema=True)
    try:
        yield config
    finally:
        await db.close_db()


@pytest.fixture(scope="session")
def catalog() -> Catalog:
    return instance.initialize()


@pytest.fixture
def translator(catalog: Catalog) -> Translator:
    return Translator(catalog, default_locale="en")


@pytest.fixture
def fake_bot(translator: Translator) -> FakeBot:
    return FakeBot(translator)


@pytest.fixture
def fake_session() -> FakeSession:
    return FakeSession()


@pytest.fixture
def make_session() -> Callable[[Any], FakeSession]:
    def factory(payload: Any) -> FakeSession:
        return FakeSession(FakeResponse(payload))

    return factory
