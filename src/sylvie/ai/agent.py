from __future__ import annotations

import asyncio
import inspect
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from sylvie.ai.client import chat_completion, check_capabilities
from sylvie.ai.providers import AIConfig
from sylvie.ai.tools import Tool, as_tool

log = logging.getLogger(__name__)

DEFAULT_MAX_HISTORY_MESSAGES = 48
DEFAULT_MAX_TOOL_ITERATIONS = 4

MemoryProvider = Callable[[str], str | Awaitable[str]]


class Agent:
    def __init__(
        self,
        system_prompt: str | None = None,
        tools: list[Callable | Tool] | None = None,
        memory_provider: MemoryProvider | None = None,
        temperature: float = 1.0,
        max_tokens: int = 700,
        max_history_messages: int = DEFAULT_MAX_HISTORY_MESSAGES,
        max_tool_iterations: int = DEFAULT_MAX_TOOL_ITERATIONS,
        memory_anchor: str | None = None,
    ):
        self._system_prompt = system_prompt
        self.memory_provider = memory_provider
        self.memory_anchor = memory_anchor
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.max_history_messages = max_history_messages
        self.max_tool_iterations = max_tool_iterations

        self.tools: dict[str, Tool] = {}
        for t in tools or []:
            self.add_tool(t)

        self._histories: dict[str, list[dict[str, Any]]] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    def get_base_system_prompt(self) -> str:
        return self._system_prompt or ""

    async def get_effective_system_prompt(
        self, session_id: str, base_prompt: str | None = None
    ) -> str:
        prompt = (
            base_prompt if base_prompt is not None else self.get_base_system_prompt()
        )
        if self.memory_provider is not None:
            extra = self.memory_provider(session_id)
            if inspect.isawaitable(extra):
                extra = await extra
            if extra:
                prompt = self._insert_memory(prompt, extra)
        return prompt

    def _insert_memory(self, prompt: str, extra: str) -> str:
        if self.memory_anchor is not None:
            index = prompt.find(self.memory_anchor)
            if index != -1:
                head = prompt[:index].rstrip("\n")
                tail = prompt[index:]
                return f"{head}\n\n{extra.strip()}\n\n{tail}"
        return prompt + extra

    def set_system_prompt(self, text: str) -> None:
        self._system_prompt = text

    def add_tool(self, func: Callable | Tool) -> None:
        wrapped = as_tool(func)
        self.tools[wrapped.name] = wrapped

    def _tools_schema(self) -> list[dict[str, Any]] | None:
        if not self.tools:
            return None
        return [t.to_openai_schema() for t in self.tools.values()]

    def _get_lock(self, session_id: str) -> asyncio.Lock:
        return self._locks.setdefault(session_id, asyncio.Lock())

    def _get_history(self, session_id: str) -> list[dict[str, Any]]:
        return self._histories.setdefault(session_id, [])

    def _trim_history(self, history: list[dict[str, Any]]) -> None:
        if len(history) > self.max_history_messages:
            del history[: len(history) - self.max_history_messages]
            while history and history[0].get("role") == "tool":
                history.pop(0)

    def reset_session(self, session_id: str) -> None:
        self._histories.pop(session_id, None)

    def reset_guild(self, guild_id: int) -> None:
        prefix = f"{guild_id}:"
        for sid in [s for s in self._histories if s.startswith(prefix)]:
            del self._histories[sid]

    def get_history(self, session_id: str) -> list[dict[str, Any]]:
        return list(self._get_history(session_id))

    async def chat(
        self,
        session_id: str,
        config: AIConfig,
        message: str | list[dict[str, Any]],
        *,
        system_prompt: str | None = None,
    ) -> str:
        types = {p["type"] for p in message} if isinstance(message, list) else set()
        check_capabilities(
            config,
            images="image_url" in types,
            pdf="file" in types,
            tools=bool(self.tools),
        )

        async with self._get_lock(session_id):
            history = self._get_history(session_id)
            history.append({"role": "user", "content": message})

            messages = [
                {
                    "role": "system",
                    "content": await self.get_effective_system_prompt(
                        session_id, system_prompt
                    ),
                },
                *history,
            ]
            tool_context = {"session_id": session_id}

            text = await self._run_completion_loop(
                config, messages, history, tool_context
            )
            self._trim_history(history)
            return text

    async def _complete(
        self, config: AIConfig, messages: list, tools: list | None
    ) -> dict[str, Any]:
        response = await chat_completion(
            config,
            messages,
            tools=tools,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
        return response["choices"][0]["message"]

    async def _run_completion_loop(
        self,
        config: AIConfig,
        messages: list[dict[str, Any]],
        history: list[dict[str, Any]],
        tool_context: dict[str, Any],
    ) -> str:
        def add(msg: dict[str, Any]) -> None:
            messages.append(msg)
            history.append(msg)

        tools_schema = self._tools_schema()

        for _ in range(self.max_tool_iterations):
            msg = await self._complete(config, messages, tools_schema)

            tool_calls = msg.get("tool_calls")
            if not tool_calls:
                content = msg.get("content") or ""
                add({"role": "assistant", "content": content})
                return content

            add(
                {
                    "role": "assistant",
                    "content": msg.get("content"),
                    "tool_calls": tool_calls,
                }
            )
            for call in tool_calls:
                result = await self._execute_tool_call(call, tool_context)
                add({"role": "tool", "tool_call_id": call["id"], "content": result})

        msg = await self._complete(config, messages, None)
        content = msg.get("content") or ""
        add({"role": "assistant", "content": content})
        return content

    async def _execute_tool_call(
        self, call: dict[str, Any], tool_context: dict[str, Any]
    ) -> str:
        fn = call.get("function", {})
        name = fn.get("name")
        raw_args = fn.get("arguments") or "{}"
        try:
            args = json.loads(raw_args)
        except json.JSONDecodeError:
            return f"Error: failed to parse arguments for tool {name}: {raw_args!r}"

        tool_obj = self.tools.get(name)
        if tool_obj is None:
            return f"Error: tool '{name}' not found."

        try:
            result = await tool_obj.call(context=tool_context, **args)
        except Exception as e:
            log.exception("Tool execution error: %s", name)
            return f"Error while executing tool '{name}': {e}"

        if result is None:
            return "OK"
        if isinstance(result, str):
            return result
        try:
            return json.dumps(result, ensure_ascii=False)
        except TypeError:
            return str(result)
