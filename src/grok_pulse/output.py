"""Structured JSON and Markdown output formatters."""

from __future__ import annotations

import json
from pathlib import Path

from grok_pulse.models import AgentReport


def render_json(report: AgentReport) -> str:
    """Render an AgentReport as pretty-printed JSON."""
    return json.dumps(report.to_dict(), indent=2)


def render_markdown(report: AgentReport) -> str:
    """Render an AgentReport as a clean Markdown report."""
    lines = [
        "# Grok Pulse Agent Report",
        "",
        f"- **Status:** `{report.status}`",
        f"- **Model:** `{report.model}`",
        f"- **Endpoint:** `{report.base_url}`",
        f"- **Dry Run:** `{report.dry_run}`",
        f"- **Total Tokens:** `{report.total_tokens}`",
        f"- **Created At:** `{report.created_at}`",
        "",
        "## Task",
        "",
        report.task,
        "",
        "## Final Answer",
        "",
        report.final_answer or "_No final answer produced._",
        "",
    ]

    if report.error:
        lines.extend(["## Error", "", f"```text\n{report.error}\n```", ""])

    if report.steps:
        lines.append("## Execution Trace")
        lines.append("")
        for step in report.steps:
            lines.append(f"### Step {step.step_number}")
            if step.assistant_content:
                lines.append(f"- **Assistant:** {step.assistant_content}")
            for tc, res in zip(step.tool_calls, step.tool_results):
                status_icon = "ok" if res.success else "err"
                lines.append(
                    f"- **Tool `{tc.name}`** (`{status_icon}`, {res.duration_ms} ms): "
                    f"`{json.dumps(tc.arguments)}`"
                )
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def format_report(report: AgentReport, fmt: str) -> str:
    """Format an AgentReport in 'json' or 'markdown'."""
    normalized = fmt.lower().strip()
    if normalized == "json":
        return render_json(report)
    if normalized in {"md", "markdown"}:
        return render_markdown(report)
    raise ValueError(f"Unsupported output format: '{fmt}' (expected 'json' or 'markdown').")


def write_report(report: AgentReport, output_path: Path, fmt: str) -> None:
    """Write a formatted report to disk."""
    rendered = format_report(report, fmt)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")
