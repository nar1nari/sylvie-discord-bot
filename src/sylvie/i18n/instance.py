from importlib.resources import files

from sylvie.i18n.catalog import Catalog

CATALOG: Catalog | None = None


def initialize() -> Catalog:
    global CATALOG

    locales = files("sylvie").joinpath("locales.yaml")
    CATALOG = Catalog.from_yaml(locales.read_text(encoding="utf-8"))

    return CATALOG
