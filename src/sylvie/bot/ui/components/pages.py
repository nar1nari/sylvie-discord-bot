from __future__ import annotations

from collections.abc import Callable, Sequence

from .card import Card

MAX_DESCRIPTION_LENGTH = 3800


def truncate(text: str, limit: int = MAX_DESCRIPTION_LENGTH) -> str:
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)] + "…"


def paginate_lines(
    lines: Sequence[str], limit: int = MAX_DESCRIPTION_LENGTH
) -> list[str]:
    pages: list[str] = []
    current: list[str] = []
    current_length = 0

    for line in lines:
        line = truncate(line, limit)

        extra = len(line) + (1 if current else 0)
        if current and current_length + extra > limit:
            pages.append("\n".join(current))
            current = [line]
            current_length = len(line)
            continue

        current.append(line)
        current_length += extra

    if current:
        pages.append("\n".join(current))

    return pages


def chunk_parts(parts: Sequence[str], limit: int = 1024) -> list[str]:
    chunks = [""]
    for part in parts:
        joined = f"{chunks[-1]}  {part}" if chunks[-1] else part
        if len(joined) <= limit:
            chunks[-1] = joined
        else:
            chunks.append(part)
    return chunks


class Pages:
    """Lazy source of Components V2 pages."""

    def __init__(self, count: int, render: Callable[[int], Card]) -> None:
        if count < 1:
            raise ValueError("at least one page is required")
        self._count = count
        self._render = render

    @classmethod
    def from_cards(cls, cards: Sequence[Card]) -> Pages:
        items = list(cards)
        if not items:
            raise ValueError("at least one page is required")
        return cls(len(items), lambda index: items[index])

    @classmethod
    def from_chunks(cls, chunks: Sequence[str], build: Callable[[str], Card]) -> Pages:
        items = list(chunks)
        if not items:
            raise ValueError("at least one page is required")
        return cls(len(items), lambda index: build(items[index]))

    def __len__(self) -> int:
        return self._count

    def render(self, index: int) -> Card:
        if not 0 <= index < self._count:
            raise IndexError(index)
        return self._render(index)
