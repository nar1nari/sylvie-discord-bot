from __future__ import annotations

from typing import Any

import aiohttp
import pytest

from sylvie.exceptions import AppError
from sylvie.http import HTTPClient
from tests.fakes import FakeResponse, FakeSession


async def test_get_json_returns_payload() -> None:
    session = FakeSession(FakeResponse({"ok": True}))
    client = HTTPClient(session=session)  # ty: ignore[invalid-argument-type]

    assert await client.get_json("https://example.com") == {"ok": True}
    assert session.calls == [("https://example.com", {})]


async def test_get_json_passes_kwargs() -> None:
    session = FakeSession(FakeResponse([]))
    client = HTTPClient(session=session)  # ty: ignore[invalid-argument-type]

    await client.get_json("https://example.com", params={"a": "1"})

    assert session.calls[0][1] == {"params": {"a": "1"}}


async def test_get_json_wraps_client_error() -> None:
    session = FakeSession(FakeResponse(error=aiohttp.ClientError("nope")))
    client = HTTPClient(session=session)  # ty: ignore[invalid-argument-type]

    with pytest.raises(AppError) as exc:
        await client.get_json("https://example.com")

    assert exc.value.key == "fetch_fail"


async def test_get_json_wraps_timeout() -> None:
    session = FakeSession(FakeResponse(error=TimeoutError()))
    client = HTTPClient(session=session)  # ty: ignore[invalid-argument-type]

    with pytest.raises(AppError) as exc:
        await client.get_json("https://example.com")

    assert exc.value.key == "fetch_fail"


async def test_injected_session_is_not_closed() -> None:
    session = FakeSession()
    client = HTTPClient(session=session)  # ty: ignore[invalid-argument-type]

    await client.close()

    assert session.closed is False
    assert client.closed is False


async def test_owned_session_is_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    session = FakeSession()

    def factory(**_: Any) -> FakeSession:
        return session

    monkeypatch.setattr("sylvie.http.aiohttp.ClientSession", factory)

    client = HTTPClient()
    await client.close()

    assert session.closed is True
    assert client.closed is True
