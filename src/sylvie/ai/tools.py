from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any, get_type_hints

_TYPE_MAP = {
    str: "string",
    int: "integer",
    float: "number",
    bool: "boolean",
    list: "array",
    dict: "object",
}


class Tool:
    def __init__(
        self,
        func: Callable,
        name: str | None = None,
        description: str | None = None,
        parameters: dict[str, Any] | None = None,
        context_params: set[str] | None = None,
    ):
        self.func = func
        self.name = name or getattr(func, "__name__", "tool")
        self.description = (
            description or (inspect.getdoc(func) or "").strip() or self.name
        )
        self.context_params = set(context_params or ())
        self.parameters = parameters or self._infer_schema(func)
        self.is_async = inspect.iscoroutinefunction(func)

    def _infer_schema(self, func: Callable) -> dict[str, Any]:
        sig = inspect.signature(func)
        try:
            hints = get_type_hints(func)
        except TypeError:
            hints = {}
        properties: dict[str, Any] = {}
        required: list[str] = []
        for pname, param in sig.parameters.items():
            if pname == "self" or pname in self.context_params:
                continue
            ptype = hints.get(pname, str)
            json_type = _TYPE_MAP.get(ptype, "string")
            properties[pname] = {"type": json_type}
            if param.default is inspect.Parameter.empty:
                required.append(pname)
        return {"type": "object", "properties": properties, "required": required}

    def to_openai_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    async def call(self, context: dict[str, Any] | None = None, **kwargs) -> Any:
        merged = dict(kwargs)
        if context:
            for pname in self.context_params:
                if pname in context:
                    merged[pname] = context[pname]
        if self.is_async:
            return await self.func(**merged)
        return self.func(**merged)


def tool(
    name: str | None = None,
    description: str | None = None,
    parameters: dict[str, Any] | None = None,
    context_params: set[str] | None = None,
):
    def decorator(func: Callable) -> Callable:
        t = Tool(
            func,
            name=name,
            description=description,
            parameters=parameters,
            context_params=context_params,
        )
        func._deepseek_tool = t  # ty: ignore[missing-attribute]
        return func

    return decorator


def as_tool(obj: Callable | Tool) -> Tool:
    if isinstance(obj, Tool):
        return obj
    existing = getattr(obj, "_deepseek_tool", None)
    if isinstance(existing, Tool):
        return existing
    return Tool(obj)
