from __future__ import annotations

from sylvie.exceptions import AppError
from sylvie.i18n.catalog import Catalog
from sylvie.i18n.errors import format_app_error
from sylvie.i18n.translator import Translator


def test_format_app_error_translates_and_formats() -> None:
    catalog = Catalog({"errors": {"boom": {"en": "Boom {x}", "ru": "Бум {x}"}}})
    translator = Translator(catalog)

    message = format_app_error(translator, AppError("boom", x=1), "ru")

    assert message == "Бум 1"


def test_format_app_error_defaults_to_key() -> None:
    catalog = Catalog({"errors": {"known": {"en": "Known"}}})
    translator = Translator(catalog)

    message = format_app_error(translator, AppError("unknown"))

    assert message == "unknown"


def test_format_app_error_custom_default() -> None:
    catalog = Catalog({"errors": {"known": {"en": "Known"}}})
    translator = Translator(catalog)

    message = format_app_error(translator, AppError("unknown"), default="fallback")

    assert message == "fallback"
