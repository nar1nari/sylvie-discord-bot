from __future__ import annotations

import asyncio
import ipaddress
import socket
from urllib.parse import urlsplit

from sylvie.exceptions import AppError

_URL_SCHEMES = frozenset(
    {
        "file",
        "ftp",
        "ftps",
        "http",
        "https",
        "rtmp",
        "rtmpe",
        "rtmpfp",
        "rtmps",
        "rtmpt",
        "rtmpte",
        "rtmpts",
        "ws",
        "wss",
    }
)


def is_url_like(raw: str) -> bool:
    value = raw.strip()
    if value.startswith("//") or "://" in value:
        return True

    try:
        scheme = urlsplit(value).scheme.lower()
    except ValueError:
        return True

    return scheme in _URL_SCHEMES


async def validate_url(raw: str) -> str:
    url = raw.strip()
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise AppError("ytdlp_invalid_url") from None

    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username:
        raise AppError("ytdlp_invalid_url")

    port = port or (443 if parts.scheme == "https" else 80)
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(
            parts.hostname, port, type=socket.SOCK_STREAM
        )
    except socket.gaierror:
        raise AppError("ytdlp_invalid_url") from None

    for info in infos:
        ip = ipaddress.ip_address(str(info[4][0]).split("%")[0])
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global:
            raise AppError("ytdlp_invalid_url")

    return url
