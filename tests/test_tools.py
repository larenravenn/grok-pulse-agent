"""Unit tests for built-in tools and ToolRegistry."""

from __future__ import annotations

from pathlib import Path

from grok_pulse.models import ToolCall
from grok_pulse.tools import ToolContext, build_default_registry


def test_file_tools_read_write_list(tmp_path: Path) -> None:
    registry = build_default_registry()
    ctx = ToolContext(workspace=tmp_path, dry_run=False)

    write_res = registry.execute(
        ToolCall(id="1", name="write_file", arguments={"path": "notes/hello.txt", "content": "hi grok"}),
        ctx,
    )
    assert write_res.success is True
    assert (tmp_path / "notes" / "hello.txt").read_text(encoding="utf-8") == "hi grok"

    read_res = registry.execute(
        ToolCall(id="2", name="read_file", arguments={"path": "notes/hello.txt"}),
        ctx,
    )
    assert read_res.success is True
    assert read_res.output == "hi grok"

    list_res = registry.execute(
        ToolCall(id="3", name="list_dir", arguments={"path": "."}),
        ctx,
    )
    assert list_res.success is True
    assert "[DIR] notes" in list_res.output


def test_file_tools_block_path_traversal(tmp_path: Path) -> None:
    registry = build_default_registry()
    ctx = ToolContext(workspace=tmp_path, dry_run=False)

    res = registry.execute(
        ToolCall(id="1", name="read_file", arguments={"path": "../secret.txt"}),
        ctx,
    )
    assert res.success is False
    assert "escapes workspace root" in res.output


def test_write_file_dry_run_does_not_modify_disk(tmp_path: Path) -> None:
    registry = build_default_registry()
    ctx = ToolContext(workspace=tmp_path, dry_run=True)

    res = registry.execute(
        ToolCall(id="1", name="write_file", arguments={"path": "out.txt", "content": "data"}),
        ctx,
    )
    assert res.success is True
    assert res.dry_run is True
    assert "[dry-run]" in res.output
    assert not (tmp_path / "out.txt").exists()


def test_web_fetch_dry_run_and_validation(tmp_path: Path) -> None:
    registry = build_default_registry()
    ctx = ToolContext(workspace=tmp_path, dry_run=True)

    ok_res = registry.execute(
        ToolCall(id="1", name="web_fetch", arguments={"url": "https://docs.x.ai/docs"}),
        ctx,
    )
    assert ok_res.success is True
    assert "[dry-run]" in ok_res.output

    bad_res = registry.execute(
        ToolCall(id="2", name="web_fetch", arguments={"url": "ftp://example.com/file"}),
        ctx,
    )
    assert bad_res.success is False
    assert "Invalid HTTP(S) URL" in bad_res.output


def test_shell_tool_guards(tmp_path: Path) -> None:
    registry = build_default_registry()

    # Disabled by default in live mode
    live_blocked = registry.execute(
        ToolCall(id="1", name="run_shell", arguments={"command": "echo hello"}),
        ToolContext(workspace=tmp_path, dry_run=False, allow_shell=False),
    )
    assert live_blocked.success is False
    assert "Shell execution is disabled" in live_blocked.output

    # Dry-run simulates safely
    dry_ok = registry.execute(
        ToolCall(id="2", name="run_shell", arguments={"command": "echo hello"}),
        ToolContext(workspace=tmp_path, dry_run=True, allow_shell=False),
    )
    assert dry_ok.success is True
    assert "[dry-run]" in dry_ok.output

    # Destructive command blocked even in dry-run
    destructive = registry.execute(
        ToolCall(id="3", name="run_shell", arguments={"command": "rm -rf /"}),
        ToolContext(workspace=tmp_path, dry_run=True, allow_shell=True),
    )
    assert destructive.success is False
    assert "Blocked potentially destructive" in destructive.output


def test_unknown_tool_returns_error(tmp_path: Path) -> None:
    registry = build_default_registry()
    res = registry.execute(
        ToolCall(id="1", name="nonexistent", arguments={}),
        ToolContext(workspace=tmp_path, dry_run=True),
    )
    assert res.success is False
    assert "Unknown tool" in res.output
