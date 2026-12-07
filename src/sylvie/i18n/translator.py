from __future__ import annotations

import logging
from typing import Any

from sylvie.i18n.catalog import Catalog

log = logging.getLogger(__name__)


def normalize_locale(locale: str) -> str:
    return locale.replace("_", "-").split("-")[0].lower()


class Translator:
    def __init__(
        self,
        catalog: Catalog,
        default_locale: str = "en",
    ) -> None:
        self.catalog = catalog
        self.default_locale = normalize_locale(default_locale)

    def translate(
        self,
        key: str,
        locale: str | None = None,
        *,
        default: str | None = None,
        **kwargs: Any,
    ) -> str:
        locale = normalize_locale(locale or self.default_locale)

        value = self.catalog.get(key, locale)

        if value is None:
            value = self.catalog.get(key, self.default_locale)

        if value is None:
            if locale in self.available_locales():
                log.warning("Missing translation: %s (%s)", key, locale)

            return default if default is not None else key

        if not isinstance(value, str):
            log.warning("Translation key is not a string: %s", key)
            return default if default is not None else key

        try:
            return value.format(**kwargs) if kwargs else value

        except KeyError, ValueError, IndexError:
            log.exception("Translation formatting failed: %s", key)
            return value

    def available_locales(self) -> list[str]:
        return self.catalog.available_locales()
