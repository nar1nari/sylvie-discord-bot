from __future__ import annotations

import yaml

from sylvie.i18n.catalog import Catalog


def _locales_of(data: dict) -> dict[tuple[str, ...], set[str]]:
    result: dict[tuple[str, ...], set[str]] = {}

    def walk(node: object, path: tuple[str, ...]) -> None:
        if not isinstance(node, dict):
            return
        if node and not any(isinstance(value, dict) for value in node.values()):
            result[path] = set(node)
            return
        for key, value in node.items():
            walk(value, path + (key,))

    walk(data, ())
    return result


def test_real_locales_parse(catalog: Catalog) -> None:
    assert catalog.available_locales() == ["en", "ru"]


def test_locales_have_identical_key_sets() -> None:
    from importlib.resources import files

    raw = files("sylvie").joinpath("locales.yaml").read_text(encoding="utf-8")
    data = yaml.safe_load(raw)

    leaves = _locales_of(data)

    assert leaves
    for path, locales in leaves.items():
        assert locales == {"en", "ru"}, f"locale mismatch at {'.'.join(path)}"


def test_all_error_keys_are_translated() -> None:
    from importlib.resources import files

    raw = files("sylvie").joinpath("locales.yaml").read_text(encoding="utf-8")
    data = yaml.safe_load(raw)

    assert set(data["errors"]) >= {"title", "unexpected", "validation_failed"}
