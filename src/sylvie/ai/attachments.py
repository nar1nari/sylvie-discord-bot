from __future__ import annotations

import base64
import mimetypes

import discord

MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_TEXT_CHARS = 30_000


def _data_url(mime: str, raw: bytes) -> str:
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


async def attachment_to_part(attachment: discord.Attachment) -> dict | None:
    if attachment.size > MAX_FILE_BYTES:
        return None
    try:
        raw = await attachment.read()
    except discord.HTTPException:
        return None

    if attachment.content_type:
        mime = attachment.content_type.split(";")[0]
    else:
        mime = mimetypes.guess_type(attachment.filename)[0] or ""

    if mime.startswith("image/"):
        return {"type": "image_url", "image_url": {"url": _data_url(mime, raw)}}

    if mime == "application/pdf":
        return {
            "type": "file",
            "file": {
                "filename": attachment.filename,
                "file_data": _data_url(mime, raw),
            },
        }

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return {
        "type": "text",
        "text": f"[File {attachment.filename}]\n{text[:MAX_TEXT_CHARS]}",
    }
