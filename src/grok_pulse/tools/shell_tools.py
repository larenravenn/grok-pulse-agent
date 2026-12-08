"""Guarded shell execution tool."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from grok_pulse.tools.base import ToolContext, ToolSpec

_BLOCKED_FRAGMENTS = (
    "rm -rf /",
    "mkfs",
    "shutdown",
    "reboot",
    ":(){",
    "format ",
)


def run_shell_handler(args: dict[str, Any], ctx: ToolContext) -> str:
    """Execute a shell command in the workspace if explicitly permitted."""
    command = str(args["command"]).strip()
    if not command:
        raise ValueError("Command must not be empty.")

    lowered = command.lower()
    for blocked in _BLOCKED_FRAGMENTS:
        if blocked in lowered:
            raise ValueError(f"Blocked potentially destructive command fragment: '{blocked}'")

    if ctx.dry_run:
        return f"[dry-run] Would execute in '{ctx.workspace}': {command}"

    if not ctx.allow_shell:
        raise PermissionError(
            "Shell execution is disabled. Pass --allow-shell (or allow_shell=True) to enable."
        )

    proc = subprocess.run(  # noqa: S602
        command,
        shell=True,
        cwd=str(Path(ctx.workspace)),
        capture_output=True,
        text=True,
        timeout=15,
    )
    output = (proc.stdout or "") + (f"\n[stderr]\n{proc.stderr}" if proc.stderr else "")
    output = output.strip() or "(no output)"
    return f"exit_code={proc.returncode}\n{output}"


def get_shell_tools() -> list[ToolSpec]:
    """Return all shell tool specifications."""
    return [
        ToolSpec(
            name="run_shell",
            description=(
                "Run a short shell command inside the workspace directory. "
                "Requires --allow-shell in live mode; simulated in --dry-run."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Shell command to execute.",
                    }
                },
                "required": ["command"],
            },
            handler=run_shell_handler,
        )
    ]
