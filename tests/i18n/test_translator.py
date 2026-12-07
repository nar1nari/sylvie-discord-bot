from __future__ import annotations

from sylvie.i18n.catalog import Catalog
from sylvie.i18n.translator import Translator, normalize_locale


def _translator() -> Translator:
    catalog = Catalog(
        {
            "greeting": {"en": "Hello, {name}!", "ru": "Привет, {name}!"},
            "plain": {"en": "Plain"},
            "broken": {"en": "Hello {missing}"},
            "not_string": {"en": ["nested"]},
        }
    )
    return Translator(catalog, default_locale="en")


def test_normalize_locale() -> None:
    assert normalize_locale("en_US") == "en"
    assert normalize_locale("RU-ru") == "ru"
    assert normalize_locale("DE") == "de"


def test_translate_default_locale() -> None:
    translator = _translator()

    assert translator.translate("plain") == "Plain"


def test_translate_formats_kwargs() -> None:
    translator = _translator()

    assert translator.translate("greeting", "en", name="Sylvie") == "Hello, Sylvie!"
    assert translator.translate("greeting", "ru", name="Сильви") == "Привет, Сильви!"


def test_translate_normalizes_locale() -> None:
    translator = _translator()

    assert translator.translate("plain", "en_US") == "Plain"


def test_translate_falls_back_to_default() -> None:
    translator = _translator()

    assert translator.translate("plain", "de") == "Plain"


def test_translate_missing_returns_key_or_default() -> None:
    translator = _translator()

    assert translator.translate("missing.key") == "missing.key"
    assert translator.translate("missing.key", default="fallback") == "fallback"


def test_translate_bad_format_returns_raw_value() -> None:
    translator = _translator()

    assert translator.translate("broken") == "Hello {missing}"


def test_translate_non_string_returns_default() -> None:
    translator = _translator()

    assert translator.translate("not_string") == "not_string"
    assert translator.translate("not_string", default="fallback") == "fallback"


def test_translate_available_locales() -> None:
    assert _translator().available_locales() == ["en", "ru"]
