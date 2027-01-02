from __future__ import annotations

from typing import Any

import litellm
import pytest

from sylvie.ai import client as client_module
from sylvie.ai.client import AIError, chat_completion, check_capabilities
from sylvie.ai.providers import AIConfig

CONFIG = AIConfig("openai", "gpt-4o-mini", "key")


class FakeModelResponse:
    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data

    def model_dump(self) -> dict[str, Any]:
        return self.data


async def test_chat_completion_success(monkeypatch: pytest.MonkeyPatch) -> None:
    async def acompletion(**kwargs: Any) -> FakeModelResponse:
        return FakeModelResponse({"choices": [], "kwargs": kwargs})

    monkeypatch.setattr(client_module.litellm, "acompletion", acompletion)
    monkeypatch.setattr(client_module.litellm, "ModelResponse", FakeModelResponse)

    result = await chat_completion(CONFIG, [{"role": "user", "content": "hi"}])

    assert result["kwargs"]["model"] == "openai/gpt-4o-mini"
    assert result["kwargs"]["api_key"] == "key"


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (litellm.AuthenticationError("x", llm_provider="p", model="m"), "ai_bad_key"),
        (litellm.NotFoundError("x", llm_provider="p", model="m"), "ai_bad_model"),
        (RuntimeError("x"), "llm_unavailable"),
    ],
)
async def test_chat_completion_maps_errors(
    monkeypatch: pytest.MonkeyPatch,
    error: Exception,
    code: str,
) -> None:
    async def acompletion(**kwargs: Any) -> Any:
        raise error

    monkeypatch.setattr(client_module.litellm, "acompletion", acompletion)

    with pytest.raises(AIError) as exc:
        await chat_completion(CONFIG, [])

    assert exc.value.code == code


async def test_chat_completion_rejects_unexpected_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def acompletion(**kwargs: Any) -> object:
        return object()

    monkeypatch.setattr(client_module.litellm, "acompletion", acompletion)
    monkeypatch.setattr(client_module.litellm, "ModelResponse", FakeModelResponse)

    with pytest.raises(AIError) as exc:
        await chat_completion(CONFIG, [])

    assert exc.value.code == "llm_unavailable"


def test_check_capabilities_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(client_module.litellm, "supports_vision", lambda model: True)
    monkeypatch.setattr(client_module.litellm, "supports_pdf_input", lambda model: True)
    monkeypatch.setattr(
        client_module.litellm, "supports_function_calling", lambda model: True
    )

    check_capabilities(CONFIG, images=True, pdf=True, tools=True)


@pytest.mark.parametrize(
    ("support_name", "flag", "code"),
    [
        ("supports_vision", "images", "ai_no_vision"),
        ("supports_pdf_input", "pdf", "ai_no_pdf"),
        ("supports_function_calling", "tools", "ai_no_tools"),
    ],
)
def test_check_capabilities_missing(
    monkeypatch: pytest.MonkeyPatch,
    support_name: str,
    flag: str,
    code: str,
) -> None:
    def support(model: str) -> bool:
        return True

    monkeypatch.setattr(client_module.litellm, support_name, lambda model: False)
    monkeypatch.setattr(client_module.litellm, "supports_vision", support)
    monkeypatch.setattr(client_module.litellm, "supports_pdf_input", support)
    monkeypatch.setattr(client_module.litellm, "supports_function_calling", support)
    monkeypatch.setattr(client_module.litellm, support_name, lambda model: False)

    kwargs = {"images": False, "pdf": False, "tools": False, flag: True}

    with pytest.raises(AIError) as exc:
        check_capabilities(CONFIG, **kwargs)

    assert exc.value.code == code


def test_check_capabilities_allows_unmapped_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = AIConfig("openrouter", "deepseek/deepseek-v4.1-flash", "key")

    def unsupported(model: str) -> bool:
        return False

    for name in (
        "supports_vision",
        "supports_pdf_input",
        "supports_function_calling",
    ):
        monkeypatch.setattr(client_module.litellm, name, unsupported)
    monkeypatch.setattr(client_module, "_is_mapped", lambda model: False)

    check_capabilities(config, images=True, pdf=True, tools=True)


def test_check_capabilities_allows_unmapped_openrouter_model() -> None:
    config = AIConfig("openrouter", "deepseek/deepseek-v4.1-flash", "key")

    check_capabilities(config, images=True, pdf=False, tools=True)


def test_check_capabilities_support_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(model: str) -> bool:
        raise RuntimeError

    monkeypatch.setattr(client_module.litellm, "supports_vision", boom)

    check_capabilities(CONFIG, images=True, pdf=False, tools=False)
