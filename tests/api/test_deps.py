from __future__ import annotations

from types import SimpleNamespace

from sylvie.api.config import ApiConfig
from sylvie.api.deps import get_config, get_gif_repository, get_locale, get_translator
from sylvie.api.gifs import FilesystemGifRepository
from sylvie.i18n.translator import Translator
from tests.fakes import FakeApp


def _request(
    translator: Translator, config: ApiConfig, headers: dict[str, str] | None = None
):
    return SimpleNamespace(
        app=FakeApp(
            config=config,
            translator=translator,
            gifs=FilesystemGifRepository(config.gifs_dir),
        ),
        headers=headers or {},
    )


def test_get_config(translator: Translator) -> None:
    config = ApiConfig()
    request = _request(translator, config)

    assert get_config(request) is config  # type: ignore[arg-type]


def test_get_translator(translator: Translator) -> None:
    config = ApiConfig()
    request = _request(translator, config)

    assert get_translator(request) is translator  # type: ignore[arg-type]


def test_get_gif_repository(translator: Translator) -> None:
    config = ApiConfig()
    request = _request(translator, config)

    assert isinstance(get_gif_repository(request), FilesystemGifRepository)  # type: ignore[arg-type]


def test_get_locale_default(translator: Translator) -> None:
    config = ApiConfig(default_locale="en")
    request = _request(translator, config)

    assert get_locale(request, translator, config) == "en"  # type: ignore[arg-type]


def test_get_locale_header(translator: Translator) -> None:
    config = ApiConfig(default_locale="en")
    request = _request(translator, config, {"accept-language": "ru"})

    assert get_locale(request, translator, config) == "ru"  # type: ignore[arg-type]


def test_get_locale_unknown_header(translator: Translator) -> None:
    config = ApiConfig(default_locale="en")
    request = _request(translator, config, {"accept-language": "fr"})

    assert get_locale(request, translator, config) == "en"  # type: ignore[arg-type]
