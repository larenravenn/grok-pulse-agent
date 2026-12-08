"""Command-line interface for Grok Pulse Agent."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from grok_pulse import __version__
from grok_pulse.config import AgentConfig
from grok_pulse.output import format_report, write_report
from grok_pulse.runner import PulseRunner
from grok_pulse.tools import build_default_registry


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="grok-pulse",
        description="Autonomous CLI research & task-runner agent for xAI Grok and OpenAI-compatible APIs.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # `run` subcommand
    run_parser = subparsers.add_parser(
        "run",
        help="Run an autonomous research or engineering task.",
    )
    run_parser.add_argument("task", help="Task prompt for the agent.")
    run_parser.add_argument("--model", default=None, help="Model name (default: GROK_MODEL or grok-4).")
    run_parser.add_argument(
        "--base-url",
        default=None,
        help="API base URL (default: XAI_BASE_URL or https://api.x.ai/v1).",
    )
    run_parser.add_argument(
        "--api-key",
        default=None,
        help="API key override (default: XAI_API_KEY or OPENAI_API_KEY).",
    )
    run_parser.add_argument(
        "--workspace",
        default=".",
        help="Workspace root for file and shell tools (default: current directory).",
    )
    run_parser.add_argument(
        "--max-steps",
        type=int,
        default=8,
        help="Maximum reasoning/tool iterations (default: 8).",
    )
    run_parser.add_argument(
        "--temperature",
        type=float,
        default=0.2,
        help="Sampling temperature (default: 0.2).",
    )
    run_parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format (default: markdown).",
    )
    run_parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional file path to write the rendered report.",
    )
    run_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run offline using MockGrokClient and simulated side-effects (no API key needed).",
    )
    run_parser.add_argument(
        "--allow-shell",
        action="store_true",
        help="Allow live shell command execution via run_shell.",
    )

    # `tools` subcommand
    tools_parser = subparsers.add_parser(
        "tools",
        help="Inspect registered tool schemas.",
    )
    tools_parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format (default: text).",
    )

    # `doctor` subcommand
    doctor_parser = subparsers.add_parser(
        "doctor",
        help="Check environment configuration and readiness.",
    )
    doctor_parser.add_argument(
        "--workspace",
        default=".",
        help="Workspace path to validate.",
    )

    return parser


def _cmd_run(args: argparse.Namespace) -> int:
    config = AgentConfig.from_env(
        api_key=args.api_key,
        base_url=args.base_url,
        model=args.model,
        workspace=args.workspace,
        max_steps=args.max_steps,
        temperature=args.temperature,
        dry_run=args.dry_run,
        allow_shell=args.allow_shell,
    )
    if not config.dry_run and not config.api_key:
        print(
            "Error: XAI_API_KEY (or OPENAI_API_KEY) is not set. Pass --dry-run for offline mode.",
            file=sys.stderr,
        )
        return 2

    runner = PulseRunner(config)
    report = runner.run(args.task)
    rendered = format_report(report, args.format)
    print(rendered)

    if args.output is not None:
        write_report(report, args.output, args.format)

    return 0 if report.status == "completed" else 1


def _cmd_tools(args: argparse.Namespace) -> int:
    registry = build_default_registry()
    if args.format == "json":
        print(json.dumps(registry.to_openai_tools(), indent=2))
    else:
        for spec in registry.list_specs():
            print(f"- {spec.name}: {spec.description}")
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    config = AgentConfig.from_env(workspace=args.workspace)
    status = {
        "version": __version__,
        "base_url": config.base_url,
        "model": config.model,
        "api_key_configured": bool(config.api_key),
        "workspace_exists": config.workspace.exists(),
        "workspace": str(config.workspace),
        "registered_tools": [s.name for s in build_default_registry().list_specs()],
    }
    print(json.dumps(status, indent=2))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "run":
        return _cmd_run(args)
    if args.command == "tools":
        return _cmd_tools(args)
    if args.command == "doctor":
        return _cmd_doctor(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
