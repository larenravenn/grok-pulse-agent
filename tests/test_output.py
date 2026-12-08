"""Unit tests for JSON and Markdown report formatters."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from grok_pulse.models import AgentReport, AgentStep, ToolCall, ToolResult
from grok_pulse.output import format_report, write_report


def _sample_report() -> AgentReport:
    return AgentReport(
        task="Analyze repo",
        model="grok-4",
        base_url="https://api.x.ai/v1",
        dry_run=True,
        status="completed",
        final_answer="Everything looks clean.",
        total_tokens=150,
        steps=[
            AgentStep(
                step_number=1,
                assistant_content="Listing files",
                tool_calls=[ToolCall(id="c1", name="list_dir", arguments={"path": "."})],
                tool_results=[
                    ToolResult(
                        tool_call_id="c1",
                        name="list_dir",
                        output="[FILE] README.md",
                        success=True,
                        dry_run=True,
                        duration_ms=1.2,
                    )
                ],
            )
        ],
    )


def test_format_json_and_markdown(tmp_path: Path) -> None:
    report = _sample_report()

    raw_json = format_report(report, "json")
    parsed = json.loads(raw_json)
    assert parsed["status"] == "completed"
    assert parsed["model"] == "grok-4"

    md = format_report(report, "markdown")
    assert "# Grok Pulse Agent Report" in md
    assert "Everything looks clean." in md
    assert "Tool `list_dir`" in md

    out_file = tmp_path / "reports" / "out.md"
    write_report(report, out_file, "markdown")
    assert out_file.is_file()
    assert "# Grok Pulse Agent Report" in out_file.read_text(encoding="utf-8")


def test_format_invalid_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported output format"):
        format_report(_sample_report(), "xml")
