"""Core data models for Grok Pulse Agent."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class ToolCall:
    """Represents a single tool invocation requested by the model."""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class ToolResult:
    """Represents the outcome of executing a tool."""

    tool_call_id: str
    name: str
    output: str
    success: bool = True
    dry_run: bool = False
    duration_ms: float = 0.0


@dataclass(frozen=True)
class AgentStep:
    """Records one reasoning + tool-execution iteration of the agent loop."""

    step_number: int
    assistant_content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_results: list[ToolResult] = field(default_factory=list)


@dataclass
class AgentReport:
    """Structured final report emitted after an autonomous run."""

    task: str
    model: str
    base_url: str
    dry_run: bool
    status: str  # "completed" | "max_steps_reached" | "error"
    final_answer: str
    steps: list[AgentStep] = field(default_factory=list)
    total_tokens: int = 0
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize the report to a JSON-compatible dictionary."""
        return asdict(self)
