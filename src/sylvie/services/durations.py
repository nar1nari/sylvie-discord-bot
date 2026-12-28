from __future__ import annotations

from datetime import timedelta

from timelength import English, FailureFlags, TimeLength

from sylvie.exceptions import AppError

MAX_TIMEOUT = timedelta(days=28)

_STRICT_ENGLISH = English(flags=FailureFlags.ALL)


def parse_duration(value: str) -> timedelta:
    """Parse a human-readable duration such as ``1d`` or ``2h30m``."""
    text = value.strip()

    if not text or text.startswith("-"):
        raise AppError("invalid_duration", value=value)

    parsed = TimeLength(text, locale=_STRICT_ENGLISH)

    if not parsed.result.success or parsed.result.seconds <= 0:
        raise AppError("invalid_duration", value=value)

    if not any(char.isalpha() for char in text) and ":" not in text:
        raise AppError("invalid_duration", value=value)

    duration = timedelta(seconds=parsed.result.seconds)

    if duration <= timedelta(0):
        raise AppError("invalid_duration", value=value)

    return duration


def parse_timeout(value: str) -> timedelta:
    duration = parse_duration(value)

    if duration > MAX_TIMEOUT:
        raise AppError("mute_too_long", days=MAX_TIMEOUT.days)

    return duration
