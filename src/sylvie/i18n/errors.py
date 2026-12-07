from __future__ import annotations

from sylvie.exceptions import AppError
from sylvie.i18n.translator import Translator


def format_app_error(
    translator: Translator,
    error: AppError,
    locale: str | None = None,
    *,
    default: str | None = None,
) -> str:
    return translator.translate(
        f"errors.{error.key}",
        locale,
        default=default if default is not None else error.key,
        **error.kwargs,
    )
