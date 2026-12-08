from __future__ import annotations

import pytest

from sylvie.i18n.catalog import Catalog


def test_from_yaml_collects_locales() -> None:
    catalog = Catalog.from_yaml(
        """
greeting:
  en: Hello
  ru: Привет
nested:
  short:
    en: Hi
    ru: Привет
"""
    )

    assert catalog.available_locales() == ["en", "ru"]
    assert catalog.get("greeting", "en") == "Hello"
    assert catalog.get("nested.short", "ru") == "Привет"


def test_from_yaml_rejects_invalid_yaml() -> None:
    with pytest.raises(RuntimeError, match="parse"):
        Catalog.from_yaml("a: [unclosed")


def test_from_yaml_rejects_non_mapping() -> None:
    with pytest.raises(RuntimeError, match="non-empty mapping"):
        Catalog.from_yaml("- a\n- b\n")


def test_from_yaml_rejects_empty() -> None:
    with pytest.raises(RuntimeError, match="non-empty mapping"):
        Catalog.from_yaml("{}")


def test_from_yaml_rejects_no_translations() -> None:
    with pytest.raises(RuntimeError, match="no translations"):
        Catalog.from_yaml("a:\n  b: {}\n")


def test_lookup_nested_and_missing() -> None:
    catalog = Catalog({"a": {"b": {"en": "x"}}, "value": "not a dict"})

    assert catalog.lookup("a.b") == {"en": "x"}
    assert catalog.lookup("a") == {"b": {"en": "x"}}
    assert catalog.lookup("a.b.c") is None
    assert catalog.lookup("value") is None
    assert catalog.lookup("missing") is None


def test_get_missing_locale() -> None:
    catalog = Catalog({"a": {"b": {"en": "x"}}})

    assert catalog.get("a.b", "ru") is None
    assert catalog.get("missing", "en") is None


def test_translated_names_deduplicates() -> None:
    catalog = Catalog(
        {"name": {"en": "Hello", "ru": "Привет", "fr": "hello", "de": None}}
    )

    assert catalog.translated_names("name") == ["Hello", "Привет"]
    assert catalog.translated_names("missing") == []


def test_subtree_returns_translated_tree() -> None:
    catalog = Catalog(
        {
            "web": {
                "hero": {"title": {"en": "Hello", "ru": "Привет"}},
                "footer": {"note": {"en": "Fallback"}},
                "ignored": 3,
            }
        }
    )

    assert catalog.subtree("web", "ru", "en") == {
        "hero": {"title": "Привет"},
        "footer": {"note": "Fallback"},
    }


def test_subtree_missing_or_leaf_returns_empty() -> None:
    catalog = Catalog({"web": {"title": {"en": "Hello", "ru": "Привет"}}})

    assert catalog.subtree("missing", "en") == {}
    assert catalog.subtree("web.title", "en") == {}


def test_collect_locales_prefers_leaf_keys() -> None:
    catalog = Catalog(
        {
            "a": {"en": "x", "ru": "y"},
            "b": {"c": {"en": "z", "de": "w"}},
        }
    )

    assert catalog.available_locales() == ["de", "en", "ru"]
