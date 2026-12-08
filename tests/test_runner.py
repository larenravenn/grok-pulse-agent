"""Unit tests for PulseRunner autonomous loop."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from grok_pulse.client import ChatResponse
from grok_pulse.config import AgentConfig
from grok_pulse.models import ToolCall
from grok_pulse.runner import PulseRunner


class _LoopingClient:
    """Fake client that always requests a tool call to test max_steps."""

    def chat(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        model: str,
        temperature: float,
    ) -> ChatResponse:
        return ChatResponse(
            content="Still checking",
            tool_calls=[ToolCall(id="loop_1", name="list_dir", arguments={"path": "."})],
            total_tokens=10,
        )


class _FailingClient:
    """Fake client that raises an exception."""

    def chat(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        model: str,
        temperature: float,
    ) -> ChatResponse:
        raise RuntimeError("Upstream 503")


def test_runner_dry_run_completes(tmp_path: Path) -> None:
    (tmp_path / "sample.py").write_text("print('ok')\n", encoding="utf-8")
    config = AgentConfig.from_env(workspace=tmp_path, dry_run=True)
    runner = PulseRunner(config)

    report = runner.run("Summarize workspace")
    assert report.status == "completed"
    assert report.dry_run is True
    assert len(report.steps) == 2
    assert report.total_tokens > 0
    assert "Dry-run research summary" in report.final_answer


def test_runner_respects_max_steps(tmp_path: Path) -> None:
    config = AgentConfig.from_env(workspace=tmp_path, dry_run=True, max_steps=2)
    runner = PulseRunner(config, client=_LoopingClient())

    report = runner.run("Loop forever")
    assert report.status == "max_steps_reached"
    assert len(report.steps) == 2
    assert report.total_tokens == 20


def test_runner_handles_client_error(tmp_path: Path) -> None:
    config = AgentConfig.from_env(workspace=tmp_path, dry_run=True)
    runner = PulseRunner(config, client=_FailingClient())

    report = runner.run("Fail gracefully")
    assert report.status == "error"
    assert report.error == "Upstream 503"
