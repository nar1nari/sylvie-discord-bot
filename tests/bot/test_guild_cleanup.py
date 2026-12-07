from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace

from sylvie.bot.cogs.guild_cleanup import GRACE_PERIOD, classify_guilds


def _settings(guild_id: int, left_at: datetime | None = None) -> SimpleNamespace:
    return SimpleNamespace(guild_id=guild_id, left_at=left_at)


def test_classify_present_clears_left_at() -> None:
    now = datetime(2026, 1, 1)
    entries = [_settings(1, now - timedelta(days=30)), _settings(2)]

    expired, to_mark, to_reset = classify_guilds(entries, {1, 2}, now)  # ty: ignore[invalid-argument-type]

    assert expired == []
    assert to_mark == []
    assert to_reset == [1]


def test_classify_absent_marks_left_at() -> None:
    now = datetime(2026, 1, 1)
    entries = [_settings(1)]

    expired, to_mark, to_reset = classify_guilds(entries, set(), now)  # ty: ignore[invalid-argument-type]

    assert expired == []
    assert to_mark == [1]
    assert to_reset == []


def test_classify_expired_after_grace() -> None:
    now = datetime(2026, 1, 1)
    entries = [
        _settings(1, now - GRACE_PERIOD),
        _settings(2, now - GRACE_PERIOD + timedelta(seconds=1)),
    ]

    expired, to_mark, to_reset = classify_guilds(entries, set(), now)  # ty: ignore[invalid-argument-type]

    assert expired == [1]
    assert to_mark == []
    assert to_reset == []


def test_classify_custom_grace() -> None:
    now = datetime(2026, 1, 1)
    entries = [_settings(1, now - timedelta(days=2))]

    expired, _, _ = classify_guilds(entries, set(), now, grace=timedelta(days=1))  # ty: ignore[invalid-argument-type]

    assert expired == [1]
