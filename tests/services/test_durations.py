from __future__ import annotations

from datetime import timedelta

import pytest

from sylvie.exceptions import AppError
from sylvie.services.durations import MAX_TIMEOUT, parse_duration, parse_timeout


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1d", timedelta(days=1)),
        ("2h30m", timedelta(hours=2, minutes=30)),
        ("1 day 5 hours", timedelta(days=1, hours=5)),
        ("1:30:00", timedelta(hours=1, minutes=30)),
        ("1.5h", timedelta(hours=1, minutes=30)),
    ],
)
def test_parse_duration(value: str, expected: timedelta) -> None:
    assert parse_duration(value) == expected


@pytest.mark.parametrize(
    "value", ["", "abc", "0", "0s", "0m", "-1h", "1д", "1d garbage"]
)
def test_parse_duration_invalid(value: str) -> None:
    with pytest.raises(AppError) as exc:
        parse_duration(value)

    assert exc.value.key == "invalid_duration"


def test_parse_timeout_accepts_maximum() -> None:
    assert parse_timeout("28d") == MAX_TIMEOUT


def test_parse_timeout_rejects_longer() -> None:
    with pytest.raises(AppError) as exc:
        parse_timeout("29d")

    assert exc.value.key == "mute_too_long"
