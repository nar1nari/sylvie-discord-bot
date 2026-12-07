from __future__ import annotations

from fastapi import APIRouter

from sylvie.api.schemas import Health

router = APIRouter(tags=["health"])


@router.get("/health", response_model=Health)
async def health() -> Health:
    return Health()
