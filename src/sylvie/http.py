from __future__ import annotations

from typing import Any

import aiohttp

from sylvie.exceptions import AppError


class HTTPClient:
    def __init__(
        self,
        timeout: float = 10,
        session: aiohttp.ClientSession | None = None,
    ) -> None:
        self._owns_session = session is None
        self._session = session or aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=timeout),
        )

    async def get_json(
        self,
        url: str,
        **kwargs: Any,
    ) -> Any:
        try:
            async with self._session.get(url, **kwargs) as response:
                response.raise_for_status()
                return await response.json()

        except (aiohttp.ClientError, TimeoutError) as exc:
            raise AppError("fetch_fail") from exc

    async def close(self) -> None:
        if self._owns_session and not self._session.closed:
            await self._session.close()

    @property
    def closed(self) -> bool:
        return self._session.closed
