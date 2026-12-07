from __future__ import annotations

from sylvie.i18n.translator import normalize_locale


def _parse_accept_language(header: str) -> list[str]:
    entries: list[tuple[float, str]] = []

    for part in header.split(","):
        pieces = part.split(";")
        token = pieces[0].strip()
        if not token or token == "*":
            continue

        quality = 1.0
        for param in pieces[1:]:
            param = param.strip()
            if param.startswith("q="):
                try:
                    quality = float(param[2:])
                except ValueError:
                    quality = 0.0

        if quality > 0:
            entries.append((quality, token))

    entries.sort(key=lambda item: item[0], reverse=True)
    return [token for _, token in entries]


def negotiate_locale(
    header: str | None,
    available: list[str],
    default: str,
) -> str:
    normalized_default = normalize_locale(default)
    by_normalized = {normalize_locale(locale): locale for locale in available}

    fallback = by_normalized.get(normalized_default, default)

    if not header:
        return fallback

    for token in _parse_accept_language(header):
        normalized = normalize_locale(token)
        if normalized in by_normalized:
            return by_normalized[normalized]

    return fallback
