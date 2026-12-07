from __future__ import annotations

import hmac
from typing import TYPE_CHECKING

from fastapi import Depends, FastAPI, Header

from sylvie.api.errors import install_error_handlers
from sylvie.exceptions import AppError

if TYPE_CHECKING:
    from sylvie.bot import Sylvie


def create_internal_app(bot: Sylvie) -> FastAPI:
    app = FastAPI(
        title="Sylvie Bot Internal",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.bot = bot
    app.state.config = bot.config
    app.state.translator = bot.translator

    install_error_handlers(app)

    def require_token(x_internal_token: str | None = Header(default=None)) -> None:
        expected = bot.config.internal_token

        if (
            not expected
            or not x_internal_token
            or not hmac.compare_digest(expected, x_internal_token)
        ):
            raise AppError("unauthorized", status_code=401)

    @app.get("/internal/health", dependencies=[Depends(require_token)])
    async def health() -> dict[str, str | None]:
        return {
            "status": "ok",
            "user_id": str(bot.user.id) if bot.user else None,
        }

    return app
