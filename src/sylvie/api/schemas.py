from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class Health(BaseModel):
    status: str = "ok"


class GifList(BaseModel):
    action: str
    gifs: list[str]


class RandomGif(BaseModel):
    action: str
    url: str


class WebI18n(BaseModel):
    locale: str
    available: list[str]
    translations: dict[str, Any]


class ErrorBody(BaseModel):
    key: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ErrorBody
