from __future__ import annotations

import socket
from typing import Any

import pytest

from sylvie.exceptions import AppError
from sylvie.net import is_url_like, validate_url


@pytest.mark.parametrize(
    "value",
    [
        "https://example.com",
        "http://example.com/a",
        "//example.com/a",
        "ftp://example.com",
        "file:///tmp/x",
        "rtmp://example.com/live",
        "ws://example.com",
    ],
)
def test_is_url_like(value: str) -> None:
    assert is_url_like(value) is True


@pytest.mark.parametrize(
    "value", ["example.com", "hello world", "/tmp/file", "not a url", ""]
)
def test_is_url_like_false(value: str) -> None:
    assert is_url_like(value) is False


class _Loop:
    def __init__(
        self,
        infos: list[tuple[Any, ...]] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.infos = infos or []
        self.error = error
        self.calls: list[tuple[str, int]] = []

    async def getaddrinfo(
        self, host: str, port: int, **_: Any
    ) -> list[tuple[Any, ...]]:
        self.calls.append((host, port))
        if self.error is not None:
            raise self.error
        return self.infos


def _patch_loop(monkeypatch: pytest.MonkeyPatch, loop: _Loop) -> None:
    monkeypatch.setattr("sylvie.net.asyncio.get_running_loop", lambda: loop)


def _info(ip: str, port: int = 80) -> tuple[Any, ...]:
    return (socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))


async def test_validate_url_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    loop = _Loop([_info("8.8.8.8", 443)])
    _patch_loop(monkeypatch, loop)

    assert await validate_url(" https://example.com/x ") == "https://example.com/x"
    assert loop.calls == [("example.com", 443)]


async def test_validate_url_default_http_port(monkeypatch: pytest.MonkeyPatch) -> None:
    loop = _Loop([_info("1.1.1.1", 80)])
    _patch_loop(monkeypatch, loop)

    assert await validate_url("http://example.com") == "http://example.com"
    assert loop.calls == [("example.com", 80)]


async def test_validate_url_ipv4_mapped(monkeypatch: pytest.MonkeyPatch) -> None:
    loop = _Loop([_info("::ffff:8.8.8.8", 443)])
    _patch_loop(monkeypatch, loop)

    assert await validate_url("https://example.com") == "https://example.com"


async def test_validate_url_invalid_scheme() -> None:
    with pytest.raises(AppError) as exc:
        await validate_url("ftp://example.com")
    assert exc.value.key == "ytdlp_invalid_url"


async def test_validate_url_missing_host() -> None:
    with pytest.raises(AppError) as exc:
        await validate_url("http:///path")
    assert exc.value.key == "ytdlp_invalid_url"


async def test_validate_url_userinfo() -> None:
    with pytest.raises(AppError) as exc:
        await validate_url("https://user@example.com")
    assert exc.value.key == "ytdlp_invalid_url"


async def test_validate_url_bad_port() -> None:
    with pytest.raises(AppError) as exc:
        await validate_url("https://example.com:notaport")
    assert exc.value.key == "ytdlp_invalid_url"


async def test_validate_url_dns_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_loop(monkeypatch, _Loop(error=socket.gaierror()))

    with pytest.raises(AppError) as exc:
        await validate_url("https://example.com")

    assert exc.value.key == "ytdlp_invalid_url"


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.1", "192.168.1.1", "::1"])
async def test_validate_url_non_global(
    monkeypatch: pytest.MonkeyPatch, ip: str
) -> None:
    _patch_loop(monkeypatch, _Loop([_info(ip)]))

    with pytest.raises(AppError) as exc:
        await validate_url("https://example.com")

    assert exc.value.key == "ytdlp_invalid_url"
