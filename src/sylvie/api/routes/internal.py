from __future__ import annotations

import hmac

from fastapi import APIRouter, Depends, Header

from sylvie.api.deps import ConfigDep
from sylvie.api.schemas import Health
from sylvie.exceptions import AppError

router = APIRouter(tags=["internal"])


def require_internal_token(
    config: ConfigDep,
    x_internal_token: str | None = Header(default=None),
) -> None:
    expected = config.internal_token

    if (
        not expected
        or not x_internal_token
        or not hmac.compare_digest(expected, x_internal_token)
    ):
        raise AppError("unauthorized", status_code=401)


@router.get(
    "/health",
    response_model=Health,
    dependencies=[Depends(require_internal_token)],
)
async def internal_health() -> Health:
    return Health()
