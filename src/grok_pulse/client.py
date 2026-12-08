"""xAI / OpenAI-compatible Chat Completions client and deterministic mock client."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Protocol

from grok_pulse.models import ToolCall


@dataclass(frozen=True)
class ChatResponse:
    """Normalized response from a chat completions endpoint."""

    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    total_tokens: int = 0


class LLMClient(Protocol):
    """Protocol for chat-completion clients."""

    def chat(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        model: str,
        temperature: float,
    ) -> ChatResponse:
        """Send a chat completion request and return a normalized response."""


class GrokClientError(RuntimeError):
    """Raised when the upstream API returns an error or invalid payload."""


class GrokClient:
    """HTTP client for xAI (https://api.x.ai/v1) and OpenAI-compatible endpoints."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.x.ai/v1",
        timeout_seconds: float = 45.0,
    ) -> None:
        if not api_key:
            raise ValueError(
                "Missing API key. Set XAI_API_KEY (or OPENAI_API_KEY), or use --dry-run."
            )
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def chat(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        model: str,
        temperature: float,
    ) -> ChatResponse:
        """Call POST /chat/completions with OpenAI-compatible tool-calling."""
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": "grok-pulse-agent/0.1",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:  # noqa: S310
                raw = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise GrokClientError(
                f"API HTTP {exc.code} from {self.base_url}: {detail}"
            ) from exc
        except urllib.error.URLError as exc:
            raise GrokClientError(
                f"Network error contacting {self.base_url}: {exc.reason}"
            ) from exc

        return _parse_chat_completion(raw)


def _parse_chat_completion(raw: dict[str, Any]) -> ChatResponse:
    """Parse an OpenAI-compatible chat completion JSON payload."""
    choices = raw.get("choices") or []
    if not choices:
        raise GrokClientError(f"API response missing 'choices': {raw}")

    message = choices[0].get("message") or {}
    content = message.get("content")
    parsed_calls: list[ToolCall] = []

    for idx, tc in enumerate(message.get("tool_calls") or []):
        fn = tc.get("function") or {}
        raw_args = fn.get("arguments", "{}")
        if isinstance(raw_args, str):
            try:
                args = json.loads(raw_args) if raw_args.strip() else {}
            except json.JSONDecodeError:
                args = {"_raw": raw_args}
        elif isinstance(raw_args, dict):
            args = raw_args
        else:
            args = {}

        parsed_calls.append(
            ToolCall(
                id=str(tc.get("id") or f"call_{idx}"),
                name=str(fn.get("name") or ""),
                arguments=args,
            )
        )

    usage = raw.get("usage") or {}
    total_tokens = int(usage.get("total_tokens") or 0)
    return ChatResponse(content=content, tool_calls=parsed_calls, total_tokens=total_tokens)


class MockGrokClient:
    """Deterministic offline client for --dry-run mode and automated testing."""

    def __init__(self) -> None:
        self._turn = 0

    def chat(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        model: str,
        temperature: float,
    ) -> ChatResponse:
        """Simulate a realistic 2-step tool-calling research flow without network calls."""
        self._turn += 1
        user_task = next(
            (m["content"] for m in messages if m.get("role") == "user"),
            "No task provided",
        )

        if self._turn == 1:
            return ChatResponse(
                content="Inspecting the workspace and gathering context before synthesizing.",
                tool_calls=[
                    ToolCall(
                        id="dry_call_1",
                        name="list_dir",
                        arguments={"path": "."},
                    ),
                    ToolCall(
                        id="dry_call_2",
                        name="web_fetch",
                        arguments={"url": "https://docs.x.ai/docs"},
                    ),
                ],
                total_tokens=140,
            )

        tool_observations = [
            m.get("content", "") for m in messages if m.get("role") == "tool"
        ]
        summary_lines = [
            f"Dry-run research summary for task: {user_task}",
            f"- Model target: {model}",
            f"- Tool observations collected: {len(tool_observations)}",
        ]
        if tool_observations:
            preview = tool_observations[0].splitlines()[0] if tool_observations[0] else ""
            summary_lines.append(f"- Workspace sample: {preview}")
        summary_lines.append(
            "Run without --dry-run and with XAI_API_KEY set to execute live Grok reasoning."
        )

        return ChatResponse(
            content="\n".join(summary_lines),
            tool_calls=[],
            total_tokens=210,
        )
