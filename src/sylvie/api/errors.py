from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from sylvie.exceptions import AppError
from sylvie.i18n.errors import format_app_error
from sylvie.i18n.locale import negotiate_locale

log = logging.getLogger(__name__)

HTTP_ERROR_KEYS = {
    401: "unauthorized",
    403: "check_failure",
    404: "http_not_found",
    405: "http_method_not_allowed",
}


def _locale(request: Request) -> str:
    translator = request.app.state.translator
    config = request.app.state.config
    return negotiate_locale(
        request.headers.get("accept-language"),
        translator.available_locales(),
        config.default_locale,
    )


def _json(
    status_code: int,
    key: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "key": key,
                "message": message,
                "details": details or {},
            }
        },
    )


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        translator = request.app.state.translator
        message = format_app_error(translator, exc, _locale(request))
        return _json(exc.status_code, exc.key, message, exc.kwargs)

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        translator = request.app.state.translator
        message = translator.translate("errors.validation_failed", _locale(request))
        details = {
            "errors": [
                {
                    "loc": list(error.get("loc", ())),
                    "msg": error.get("msg", ""),
                    "type": error.get("type", ""),
                }
                for error in exc.errors()
            ]
        }
        return _json(422, "validation_failed", message, details)

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http_error(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        translator = request.app.state.translator
        key = HTTP_ERROR_KEYS.get(exc.status_code, "unexpected")
        message = translator.translate(f"errors.{key}", _locale(request))
        return _json(exc.status_code, key, message)

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(
        request: Request, exc: Exception
    ) -> JSONResponse:
        log.error(
            "Unhandled API error",
            exc_info=(type(exc), exc, exc.__traceback__),
        )
        translator = request.app.state.translator
        message = translator.translate("errors.unexpected", _locale(request))
        return _json(500, "unexpected", message)
