"""Unit tests for the grok-pulse CLI."""

from __future__ import annotations

import json
from pathlib import Path

from grok_pulse.cli import main


def test_cli_tools_json(capsys) -> None:  # noqa: ANN001
    code = main(["tools", "--format", "json"])
    assert code == 0
    captured = capsys.readouterr()
    schemas = json.loads(captured.out)
    names = {item["function"]["name"] for item in schemas}
    assert {"list_dir", "read_file", "write_file", "web_fetch", "run_shell"} <= names


def test_cli_doctor(tmp_path: Path, capsys) -> None:  # noqa: ANN001
    code = main(["doctor", "--workspace", str(tmp_path)])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["base_url"] == "https://api.x.ai/v1"
    assert data["workspace_exists"] is True


def test_cli_run_dry_run_json_output(tmp_path: Path, capsys) -> None:  # noqa: ANN001
    out_file = tmp_path / "report.json"
    code = main(
        [
            "run",
            "Check project files",
            "--workspace",
            str(tmp_path),
            "--dry-run",
            "--format",
            "json",
            "--output",
            str(out_file),
        ]
    )
    assert code == 0
    stdout_data = json.loads(capsys.readouterr().out)
    assert stdout_data["status"] == "completed"
    assert out_file.is_file()


def test_cli_run_without_api_key_fails_cleanly(monkeypatch, tmp_path: Path, capsys) -> None:  # noqa: ANN001
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    code = main(["run", "Live task", "--workspace", str(tmp_path)])
    assert code == 2
    assert "XAI_API_KEY" in capsys.readouterr().err
