from __future__ import annotations

from typing import Any

import pytest

from sylvie.ai.tools import Tool, as_tool, tool


def _add(a: int, b: str = "x") -> str:
    """Add things."""
    return f"{a}{b}"


async def _async_add(a: int, *, session_id: str) -> int:
    return a


def test_infers_schema_and_description() -> None:
    tool_obj = Tool(_add)

    assert tool_obj.name == "_add"
    assert tool_obj.description == "Add things."
    assert tool_obj.parameters == {
        "type": "object",
        "properties": {"a": {"type": "integer"}, "b": {"type": "string"}},
        "required": ["a"],
    }
    assert tool_obj.is_async is False


def test_async_tool_schema() -> None:
    tool_obj = Tool(_async_add, context_params={"session_id"})

    assert tool_obj.is_async is True
    assert tool_obj.parameters["properties"] == {"a": {"type": "integer"}}
    assert tool_obj.parameters["required"] == ["a"]


def test_explicit_metadata() -> None:
    tool_obj = Tool(
        _add,
        name="custom",
        description="Custom",
        parameters={"type": "object", "properties": {}, "required": []},
    )

    assert tool_obj.name == "custom"
    assert tool_obj.description == "Custom"
    assert tool_obj.to_openai_schema() == {
        "type": "function",
        "function": {
            "name": "custom",
            "description": "Custom",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    }


def test_description_falls_back_to_name() -> None:
    def bare(a: int) -> int:
        return a

    tool_obj = Tool(bare)

    assert tool_obj.description == "bare"


async def test_call_sync() -> None:
    tool_obj = Tool(_add)

    assert await tool_obj.call(a=1, b="y") == "1y"


async def test_call_async_with_context() -> None:
    tool_obj = Tool(_async_add, context_params={"session_id"})

    assert await tool_obj.call({"session_id": "sid"}, a=3) == 3


async def test_call_without_context() -> None:
    tool_obj = Tool(_async_add, context_params={"session_id"})

    with pytest.raises(TypeError):
        await tool_obj.call(None, a=3)


def test_decorator_sets_tool_and_as_tool() -> None:
    @tool(name="decorated")
    def func(a: int) -> int:
        return a

    tool_obj = as_tool(func)

    assert tool_obj is func._deepseek_tool  # type: ignore[attr-defined]
    assert tool_obj.name == "decorated"


def test_as_tool_creates_wrapper() -> None:
    def func(a: int) -> int:
        return a

    first = as_tool(func)
    second = as_tool(func)

    assert isinstance(first, Tool)
    assert first is not second


def test_as_tool_returns_tool_instance() -> None:
    tool_obj = Tool(_add)

    assert as_tool(tool_obj) is tool_obj


def test_type_hints_failure_falls_back_to_string(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(_: Any) -> Any:
        raise TypeError("nope")

    monkeypatch.setattr("sylvie.ai.tools.get_type_hints", boom)

    def func(value: int) -> int:
        return value

    tool_obj = Tool(func)

    assert tool_obj.parameters["properties"]["value"] == {"type": "string"}
