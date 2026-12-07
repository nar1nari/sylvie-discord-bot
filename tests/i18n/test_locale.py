from __future__ import annotations

import pytest

from sylvie.i18n.locale import _parse_accept_language, negotiate_locale


def test_parse_accept_language_sorting() -> None:
    header = "ru;q=0.5, en-US;q=0.9, de;q=0.1"

    assert _parse_accept_language(header) == ["en-US", "ru", "de"]


def test_parse_accept_language_ignores_wildcard_and_zero() -> None:
    header = "*, en;q=0, ru;q=0.8"

    assert _parse_accept_language(header) == ["ru"]


def test_parse_accept_language_malformed_quality() -> None:
    header = "en;q=bad, ru;q=0.2"

    assert _parse_accept_language(header) == ["ru"]


def test_parse_accept_language_empty_parts() -> None:
    assert _parse_accept_language(", ,") == []


def test_negotiate_locale_no_header() -> None:
    assert negotiate_locale(None, ["en", "ru"], "en") == "en"
    assert negotiate_locale("", ["en", "ru"], "ru") == "ru"


def test_negotiate_locale_matches_region() -> None:
    assert negotiate_locale("en-US,en;q=0.9", ["en", "ru"], "ru") == "en"


def test_negotiate_locale_quality_order() -> None:
    assert negotiate_locale("ru;q=0.4, de;q=0.9", ["en", "ru"], "en") == "ru"


def test_negotiate_locale_fallback_unknown() -> None:
    assert negotiate_locale("fr, de;q=0.8", ["en", "ru"], "en") == "en"


def test_negotiate_locale_default_aliases() -> None:
    assert negotiate_locale(None, ["en", "ru"], "ru-RU") == "ru"


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("RU", "ru"),
        ("ru-RU,ru;q=0.9", "ru"),
        ("en_GB", "en"),
    ],
)
def test_negotiate_locale_variants(header: str, expected: str) -> None:
    assert negotiate_locale(header, ["en", "ru"], "en") == expected
