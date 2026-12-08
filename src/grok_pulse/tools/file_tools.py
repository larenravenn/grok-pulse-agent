"""Workspace-sandboxed file tools."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from grok_pulse.tools.base import ToolContext, ToolSpec


def _resolve_safe_path(workspace: Path, raw_path: str) -> Path:
    """Resolve a path relative to workspace and block directory traversal."""
    root = workspace.resolve()
    target = (root / raw_path).resolve()
    if target != root and root not in target.parents:
        raise ValueError(f"Path '{raw_path}' escapes workspace root '{root}'.")
    return target


def list_dir_handler(args: dict[str, Any], ctx: ToolContext) -> str:
    """List files and directories inside a workspace-relative path."""
    raw_path = str(args.get("path", "."))
    target = _resolve_safe_path(Path(ctx.workspace), raw_path)
    if not target.exists():
        raise FileNotFoundError(f"Directory not found: {raw_path}")
    if not target.is_dir():
        raise NotADirectoryError(f"Not a directory: {raw_path}")

    entries = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    lines = [
        f"{'[DIR]' if entry.is_dir() else '[FILE]'} {entry.name}"
        for entry in entries[:100]
    ]
    return "\n".join(lines) if lines else "(empty directory)"


def read_file_handler(args: dict[str, Any], ctx: ToolContext) -> str:
    """Read a UTF-8 text file inside the workspace."""
    raw_path = str(args["path"])
    max_chars = int(args.get("max_chars", 8000))
    target = _resolve_safe_path(Path(ctx.workspace), raw_path)
    if not target.is_file():
        raise FileNotFoundError(f"File not found: {raw_path}")

    content = target.read_text(encoding="utf-8", errors="replace")
    if len(content) > max_chars:
        return content[:max_chars] + f"\n... [truncated to {max_chars} chars]"
    return content


def write_file_handler(args: dict[str, Any], ctx: ToolContext) -> str:
    """Write a UTF-8 text file inside the workspace (simulated in dry-run mode)."""
    raw_path = str(args["path"])
    content = str(args["content"])
    target = _resolve_safe_path(Path(ctx.workspace), raw_path)

    if ctx.dry_run:
        return f"[dry-run] Would write {len(content)} chars to '{raw_path}'."

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Wrote {len(content)} chars to '{raw_path}'."


def get_file_tools() -> list[ToolSpec]:
    """Return all file tool specifications."""
    return [
        ToolSpec(
            name="list_dir",
            description="List files and subdirectories in a workspace-relative directory.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative directory path (default '.').",
                    }
                },
                "required": [],
            },
            handler=list_dir_handler,
        ),
        ToolSpec(
            name="read_file",
            description="Read the contents of a UTF-8 text file inside the workspace.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Workspace-relative file path.",
                    },
                    "max_chars": {
                        "type": "integer",
                        "description": "Maximum characters to return (default 8000).",
                    },
                },
                "required": ["path"],
            },
            handler=read_file_handler,
        ),
        ToolSpec(
            name="write_file",
            description="Write text content to a workspace-relative file.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Workspace-relative file path.",
                    },
                    "content": {
                        "type": "string",
                        "description": "Full text content to write.",
                    },
                },
                "required": ["path", "content"],
            },
            handler=write_file_handler,
        ),
    ]
