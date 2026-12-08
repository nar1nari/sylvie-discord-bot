from __future__ import annotations

from fastapi import APIRouter, Query, Request

from sylvie.api.deps import ConfigDep, TranslatorDep
from sylvie.api.schemas import WebI18n
from sylvie.i18n.locale import negotiate_locale
from sylvie.i18n.translator import normalize_locale

router = APIRouter(prefix="/web", tags=["web"])


def _resolve_locale(
    request: Request,
    translator: TranslatorDep,
    config: ConfigDep,
    requested: str | None,
) -> str:
    available = translator.available_locales()

    if requested:
        normalized = normalize_locale(requested)
        for locale in available:
            if normalize_locale(locale) == normalized:
                return locale

    return negotiate_locale(
        request.headers.get("accept-language"),
        available,
        config.default_locale,
    )


@router.get("/i18n", response_model=WebI18n)
async def web_i18n(
    request: Request,
    translator: TranslatorDep,
    config: ConfigDep,
    locale: str | None = Query(default=None),
) -> WebI18n:
    resolved = _resolve_locale(request, translator, config, locale)

    return WebI18n(
        locale=resolved,
        available=translator.available_locales(),
        translations=translator.catalog.subtree(
            "web",
            resolved,
            translator.default_locale,
        ),
    )
