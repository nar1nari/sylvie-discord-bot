from __future__ import annotations

import logging
from typing import Any

import litellm

from sylvie.ai.providers import AIConfig

log = logging.getLogger(__name__)

litellm.drop_params = True
litellm.suppress_debug_info = True


class AIError(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _is_mapped(model: str) -> bool:
    try:
        model_name, provider, _, _ = litellm.get_llm_provider(model)
    except Exception:  # noqa: BLE001
        return False
    return any(
        candidate in litellm.model_cost
        for candidate in (model, model_name, f"{provider}/{model_name}")
    )


def _supports(check, model: str) -> bool:
    if not _is_mapped(model):
        return True
    try:
        return bool(check(model=model))
    except Exception:  # noqa: BLE001
        return True


def check_capabilities(
    config: AIConfig, *, images: bool, pdf: bool, tools: bool
) -> None:
    model = config.litellm_model
    if images and not _supports(litellm.supports_vision, model):
        raise AIError("ai_no_vision")
    if pdf and not _supports(litellm.supports_pdf_input, model):
        raise AIError("ai_no_pdf")
    if tools and not _supports(litellm.supports_function_calling, model):
        raise AIError("ai_no_tools")


async def chat_completion(
    config: AIConfig,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None = None,
    **params: Any,
) -> dict[str, Any]:
    try:
        response = await litellm.acompletion(
            model=config.litellm_model,
            api_key=config.api_key,
            messages=messages,
            tools=tools,
            stream=False,
            timeout=60,
            num_retries=2,
            **params,
        )
    except litellm.AuthenticationError as e:
        raise AIError("ai_bad_key") from e
    except litellm.NotFoundError as e:
        raise AIError("ai_bad_model") from e
    except Exception as e:
        raise AIError("llm_unavailable") from e

    if not isinstance(response, litellm.ModelResponse):
        raise AIError("llm_unavailable")
    return response.model_dump()
