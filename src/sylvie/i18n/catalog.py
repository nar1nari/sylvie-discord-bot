import logging
from typing import Any

import yaml

log = logging.getLogger(__name__)


class Catalog:
    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data
        self._locales = self._collect_locales(data)

    @classmethod
    def from_yaml(cls, content: str) -> Catalog:
        try:
            data = yaml.safe_load(content)
        except yaml.YAMLError as exc:
            raise RuntimeError("Failed to parse locales YAML") from exc

        if not isinstance(data, dict) or not data:
            raise RuntimeError("Locales YAML must be a non-empty mapping")

        catalog = cls(data)

        if not catalog.available_locales():
            raise RuntimeError("Locales YAML contains no translations")

        return catalog

    @staticmethod
    def _collect_locales(data: dict[str, Any]) -> list[str]:
        found: set[str] = set()

        def walk(node: Any) -> None:
            if not isinstance(node, dict):
                return
            if node and not any(isinstance(v, dict) for v in node.values()):
                found.update(str(k) for k in node)
                return
            for v in node.values():
                walk(v)

        walk(data)
        return sorted(found)

    def lookup(self, key: str) -> dict[str, Any] | None:
        node: Any = self._data

        for part in key.split("."):
            if not isinstance(node, dict):
                return None
            node = node.get(part)

        return node if isinstance(node, dict) else None

    def get(self, key: str, locale: str) -> Any | None:
        node = self.lookup(key)
        if node is None:
            return None
        return node.get(locale)

    def translated_names(self, key: str) -> list[str]:
        node = self.lookup(key)
        if not node:
            return []

        seen: set[str] = set()
        names: list[str] = []

        for value in node.values():
            if value is None:
                continue

            value = str(value)
            normalized = value.lower()

            if normalized not in seen:
                seen.add(normalized)
                names.append(value)

        return names

    def available_locales(self) -> list[str]:
        return self._locales

    def subtree(
        self,
        key: str,
        locale: str,
        default_locale: str = "en",
    ) -> dict[str, Any]:
        node = self.lookup(key)

        if node is None or not any(isinstance(v, dict) for v in node.values()):
            return {}

        return self._translate_tree(node, locale, default_locale)

    def _translate_tree(
        self,
        node: dict[str, Any],
        locale: str,
        default_locale: str,
    ) -> dict[str, Any]:
        result: dict[str, Any] = {}

        for key, value in node.items():
            if not isinstance(value, dict):
                continue

            if any(isinstance(child, dict) for child in value.values()):
                result[key] = self._translate_tree(value, locale, default_locale)
                continue

            translated = value.get(locale, value.get(default_locale))

            if isinstance(translated, str):
                result[key] = translated

        return result
