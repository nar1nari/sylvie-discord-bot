from __future__ import annotations

import base64

import discord
import pytest

from sylvie.ai.attachments import MAX_FILE_BYTES, MAX_TEXT_CHARS, attachment_to_part


class FakeAttachment:
    def __init__(
        self,
        *,
        data: bytes = b"",
        size: int | None = None,
        filename: str = "file.txt",
        content_type: str | None = None,
        error: Exception | None = None,
    ) -> None:
        self.data = data
        self.size = len(data) if size is None else size
        self.filename = filename
        self.content_type = content_type
        self.error = error

    async def read(self) -> bytes:
        if self.error is not None:
            raise self.error
        return self.data


async def test_image_part() -> None:
    attachment = FakeAttachment(
        data=b"img",
        filename="a.png",
        content_type="image/png; charset=binary",
    )

    part = await attachment_to_part(attachment)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    assert part is not None
    assert part["type"] == "image_url"
    assert part["image_url"]["url"] == (
        "data:image/png;base64," + base64.b64encode(b"img").decode()
    )


async def test_pdf_part() -> None:
    attachment = FakeAttachment(
        data=b"%PDF",
        filename="doc.pdf",
        content_type="application/pdf",
    )

    part = await attachment_to_part(attachment)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    assert part is not None
    assert part["type"] == "file"
    assert part["file"]["filename"] == "doc.pdf"
    assert part["file"]["file_data"].startswith("data:application/pdf;base64,")


async def test_text_part_from_guessed_mime() -> None:
    attachment = FakeAttachment(data=b"hello", filename="a.txt")

    part = await attachment_to_part(attachment)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    assert part is not None
    assert part["type"] == "text"
    assert part["text"] == "[File a.txt]\nhello"


async def test_text_part_is_truncated() -> None:
    attachment = FakeAttachment(data=b"x" * (MAX_TEXT_CHARS + 10), filename="a.bin")

    part = await attachment_to_part(attachment)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    assert part is not None
    assert len(part["text"]) == len("[File a.bin]\n") + MAX_TEXT_CHARS


async def test_undecodable_text_returns_none() -> None:
    attachment = FakeAttachment(data=b"\xff\xfe", filename="a.bin")

    assert await attachment_to_part(attachment) is None  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]


async def test_too_large_returns_none_without_reading() -> None:
    attachment = FakeAttachment(data=b"x", size=MAX_FILE_BYTES + 1)

    assert await attachment_to_part(attachment) is None  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]


async def test_read_error_returns_none() -> None:
    error = discord.HTTPException.__new__(discord.HTTPException)
    attachment = FakeAttachment(error=error)

    assert await attachment_to_part(attachment) is None  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]


@pytest.mark.parametrize(
    ("content_type", "filename", "expected"),
    [
        ("image/jpeg", "a.jpg", "image_url"),
        ("application/pdf", "a.pdf", "file"),
        ("text/plain", "a.txt", "text"),
    ],
)
async def test_part_types(content_type: str, filename: str, expected: str) -> None:
    attachment = FakeAttachment(
        data=b"data", filename=filename, content_type=content_type
    )

    part = await attachment_to_part(attachment)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    assert part is not None
    assert part["type"] == expected
