from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Self

from sylvie.config import Config
from sylvie.i18n.translator import Translator


class FakeResponse:
    def __init__(
        self,
        payload: Any = None,
        *,
        error: Exception | None = None,
    ) -> None:
        self.payload = payload
        self.error = error

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        return None

    def raise_for_status(self) -> None:
        if self.error is not None:
            raise self.error

    async def json(self) -> Any:
        return self.payload


class FakeSession:
    def __init__(self, response: FakeResponse | None = None) -> None:
        self.response = response or FakeResponse()
        self.closed = False
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def get(self, url: str, **kwargs: Any) -> FakeResponse:
        self.calls.append((url, kwargs))
        return self.response

    async def close(self) -> None:
        self.closed = True


class FakeBot:
    def __init__(
        self,
        translator: Translator,
        config: Config | None = None,
    ) -> None:
        self.translator = translator
        self.config = config or Config()
        self.user = SimpleNamespace(id=999)

    def t(
        self,
        key: str,
        locale: str | None = None,
        *,
        default: str | None = None,
        **kwargs: Any,
    ) -> str:
        return self.translator.translate(
            key,
            locale or self.config.default_locale,
            default=default,
            **kwargs,
        )


class FakeApp:
    def __init__(self, **state: Any) -> None:
        self.state = SimpleNamespace(**state)
