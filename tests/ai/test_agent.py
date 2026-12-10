from __future__ import annotations

from typing import Any

import pytest

from sylvie.ai.agent import Agent
from sylvie.ai.providers import AIConfig

CONFIG = AIConfig("openai", "gpt-4o-mini", "key")


def _message(
    content: str | None = None,
    tool_calls: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "choices": [
            {
                "message": {
                    "content": content,
                    "tool_calls": tool_calls,
                }
            }
        ]
    }


@pytest.fixture(autouse=True)
def _no_capability_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sylvie.ai.agent.check_capabilities", lambda *a, **k: None)


async def test_chat_simple(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict[str, Any]] = []

    async def fake(config: Any, messages: Any, tools: Any = None, **params: Any):
        calls.append({"messages": messages, "tools": tools, "params": params})
        return _message("hello")

    monkeypatch.setattr("sylvie.ai.agent.chat_completion", fake)

    agent = Agent()
    assert await agent.chat("s:1", CONFIG, "hi") == "hello"

    assert [m["role"] for m in agent.get_history("s:1")] == ["user", "assistant"]
    assert calls[0]["tools"] is None
    assert calls[0]["params"]["temperature"] == 1.0
    assert calls[0]["params"]["max_tokens"] == 700


async def test_chat_history_is_isolated_per_session(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake(*args: Any, **kwargs: Any):
        return _message("ok")

    monkeypatch.setattr("sylvie.ai.agent.chat_completion", fake)

    agent = Agent()
    await agent.chat("s:1", CONFIG, "a")
    await agent.chat("s:2", CONFIG, "b")

    assert len(agent.get_history("s:1")) == 2
    assert len(agent.get_history("s:2")) == 2


async def test_chat_tool_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    responses = [
        _message(
            tool_calls=[
                {
                    "id": "call-1",
                    "function": {"name": "echo", "arguments": '{"text": "x"}'},
                }
            ]
        ),
        _message("done"),
    ]

    async def fake(config: Any, messages: Any, tools: Any = None, **params: Any):
        return responses.pop(0)

    monkeypatch.setattr("sylvie.ai.agent.chat_completion", fake)

    async def echo(text: str) -> str:
        return f"echo:{text}"

    agent = Agent(tools=[echo])
    assert await agent.chat("s:1", CONFIG, "hi") == "done"

    history = agent.get_history("s:1")
    assert [m["role"] for m in history] == ["user", "assistant", "tool", "assistant"]
    assert history[2]["content"] == "echo:x"


async def test_tool_result_none_and_non_serializable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    responses = [
        _message(
            tool_calls=[
                {"id": "1", "function": {"name": "none", "arguments": "{}"}},
                {"id": "2", "function": {"name": "obj", "arguments": "{}"}},
            ]
        ),
        _message("done"),
    ]

    async def fake(*args: Any, **kwargs: Any):
        return responses.pop(0)

    monkeypatch.setattr("sylvie.ai.agent.chat_completion", fake)

    async def none() -> None:
        return None

    async def obj() -> object:
        return object()

    agent = Agent(tools=[none, obj])
    await agent.chat("s:1", CONFIG, "hi")

    history = agent.get_history("s:1")
    assert history[2]["content"] == "OK"
    assert history[3]["content"].startswith("<object object at ")


async def test_tool_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    responses = [
        _message(
            tool_calls=[
                {"id": "1", "function": {"name": "missing", "arguments": "{}"}},
                {"id": "2", "function": {"name": "echo", "arguments": "not json"}},
                {"id": "3", "function": {"name": "boom", "arguments": "{}"}},
            ]
        ),
        _message("done"),
    ]

    async def fake(*args: Any, **kwargs: Any):
        return responses.pop(0)

    monkeypatch.setattr("sylvie.ai.agent.chat_completion", fake)

    async def echo(text: str) -> str:
        return text

    async def boom() -> str:
        raise RuntimeError("failure")

    agent = Agent(tools=[echo, boom])
    await agent.chat("s:1", CONFIG, "hi")

    history = agent.get_history("s:1")
    assert "not found" in history[2]["content"]
    assert "failed to parse arguments" in history[3]["content"]
    assert "failure" in history[4]["content"]


async def test_tool_iteration_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    responses = [
        _message(
            tool_calls=[
                {"id": "1", "function": {"name": "echo", "arguments": '{"text":"x"}'}}
            ]
        ),
        _message("final"),
    ]

    async def fake(config: Any, messages: Any, tools: Any = None, **params: Any):
        return responses.pop(0)

    monkeypatch.setattr("sylvie.ai.agent.chat_completion", fake)

    async def echo(text: str) -> str:
        return text

    agent = Agent(tools=[echo], max_tool_iterations=1)
    assert await agent.chat("s:1", CONFIG, "hi") == "final"


def test_trim_history_drops_leading_tool_messages() -> None:
    agent = Agent(max_history_messages=2)
    history = [
        {"role": "tool", "content": "x"},
        {"role": "tool", "content": "y"},
        {"role": "user", "content": "z"},
    ]

    agent._trim_history(history)

    assert history == [{"role": "user", "content": "z"}]


def test_tools_schema() -> None:
    def echo(text: str) -> str:
        return text

    assert Agent()._tools_schema() is None
    schema = Agent(tools=[echo])._tools_schema()
    assert schema is not None
    assert schema[0]["function"]["name"] == "echo"


def test_reset_session_and_guild() -> None:
    agent = Agent()
    agent._histories["1:a"] = [{"role": "user", "content": "x"}]
    agent._histories["1:b"] = [{"role": "user", "content": "x"}]
    agent._histories["2:a"] = [{"role": "user", "content": "x"}]

    agent.reset_session("1:a")
    agent.reset_guild(1)

    assert set(agent._histories) == {"2:a"}


async def test_memory_provider_sync() -> None:
    agent = Agent(system_prompt="base", memory_provider=lambda sid: " extra")

    assert await agent.get_effective_system_prompt("s") == "base extra"


async def test_memory_provider_async() -> None:
    async def provider(sid: str) -> str:
        return f" {sid}"

    agent = Agent(system_prompt="base", memory_provider=provider)

    assert await agent.get_effective_system_prompt("s") == "base s"


async def test_memory_provider_empty() -> None:
    agent = Agent(system_prompt="base", memory_provider=lambda sid: "")

    assert await agent.get_effective_system_prompt("s") == "base"


async def test_memory_is_inserted_before_anchor() -> None:
    agent = Agent(
        system_prompt="intro\n<task>do it</task>",
        memory_provider=lambda sid: "\n\nfacts",
        memory_anchor="<task>",
    )

    prompt = await agent.get_effective_system_prompt("s")

    assert prompt == "intro\n\nfacts\n\n<task>do it</task>"


async def test_memory_anchor_missing_appends() -> None:
    agent = Agent(
        system_prompt="base",
        memory_provider=lambda sid: " extra",
        memory_anchor="<task>",
    )

    assert await agent.get_effective_system_prompt("s") == "base extra"


async def test_set_system_prompt() -> None:
    agent = Agent(system_prompt="base")

    agent.set_system_prompt("new")

    assert agent.get_base_system_prompt() == "new"


async def test_chat_passes_capability_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    def check(config: Any, **kwargs: Any) -> None:
        captured.update(kwargs)

    async def fake(*args: Any, **kwargs: Any):
        return _message("ok")

    monkeypatch.setattr("sylvie.ai.agent.check_capabilities", check)
    monkeypatch.setattr("sylvie.ai.agent.chat_completion", fake)

    agent = Agent()
    await agent.chat(
        "s:1",
        CONFIG,
        [
            {"type": "text", "text": "hi"},
            {"type": "image_url", "image_url": {"url": "x"}},
            {"type": "file", "file": {}},
        ],
    )

    assert captured == {"images": True, "pdf": True, "tools": False}


async def test_chat_adds_tools_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    def check(config: Any, **kwargs: Any) -> None:
        captured.update(kwargs)

    async def fake(*args: Any, **kwargs: Any):
        return _message("ok")

    monkeypatch.setattr("sylvie.ai.agent.check_capabilities", check)
    monkeypatch.setattr("sylvie.ai.agent.chat_completion", fake)

    async def echo(text: str) -> str:
        return text

    await Agent(tools=[echo]).chat("s:1", CONFIG, "hi")

    assert captured["tools"] is True
