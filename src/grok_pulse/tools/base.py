"""Tool registry and base definitions for Grok Pulse Agent."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable

from grok_pulse.models import ToolCall, ToolResult


@dataclass(frozen=True)
class ToolContext:
    """Execution context passed to every tool handler."""

    workspace: Any  # pathlib.Path
    dry_run: bool = False
    allow_shell: bool = False


ToolHandler = Callable[[dict[str, Any], ToolContext], str]


@dataclass(frozen=True)
class ToolSpec:
    """Definition of a callable tool exposed to the LLM."""

    name: str
    description: str
    parameters: dict[str, Any]
    handler: ToolHandler

    def to_openai_schema(self) -> dict[str, Any]:
        """Convert to OpenAI / xAI function-calling tool schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    """Holds registered tools and dispatches tool calls safely."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        """Register a tool specification."""
        self._tools[spec.name] = spec

    def list_specs(self) -> list[ToolSpec]:
        """Return all registered tool specifications."""
        return list(self._tools.values())

    def to_openai_tools(self) -> list[dict[str, Any]]:
        """Return all tool schemas in xAI / OpenAI tool-calling format."""
        return [spec.to_openai_schema() for spec in self._tools.values()]

    def execute(self, call: ToolCall, ctx: ToolContext) -> ToolResult:
        """Execute a single ToolCall and capture timing/errors."""
        start = time.perf_counter()
        spec = self._tools.get(call.name)
        if spec is None:
            elapsed = (time.perf_counter() - start) * 1000.0
            return ToolResult(
                tool_call_id=call.id,
                name=call.name,
                output=f"Error: Unknown tool '{call.name}'.",
                success=False,
                dry_run=ctx.dry_run,
                duration_ms=round(elapsed, 2),
            )

        try:
            output = spec.handler(call.arguments, ctx)
            elapsed = (time.perf_counter() - start) * 1000.0
            return ToolResult(
                tool_call_id=call.id,
                name=call.name,
                output=output,
                success=True,
                dry_run=ctx.dry_run,
                duration_ms=round(elapsed, 2),
            )
        except Exception as exc:  # noqa: BLE001
            elapsed = (time.perf_counter() - start) * 1000.0
            return ToolResult(
                tool_call_id=call.id,
                name=call.name,
                output=f"Error executing '{call.name}': {exc}",
                success=False,
                dry_run=ctx.dry_run,
                duration_ms=round(elapsed, 2),
            )
