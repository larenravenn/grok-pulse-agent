"""Configuration management for Grok Pulse Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_XAI_BASE_URL = "https://api.x.ai/v1"
DEFAULT_GROK_MODEL = "grok-4"


@dataclass(frozen=True)
class AgentConfig:
    """Runtime configuration for the Grok Pulse agent."""

    api_key: str = ""
    base_url: str = DEFAULT_XAI_BASE_URL
    model: str = DEFAULT_GROK_MODEL
    workspace: Path = Path(".")
    max_steps: int = 8
    temperature: float = 0.2
    timeout_seconds: float = 45.0
    dry_run: bool = False
    allow_shell: bool = False
    system_prompt: str = (
        "You are Grok Pulse, an autonomous research and engineering task-runner. "
        "Use the provided tools carefully to inspect files, fetch public web pages, "
        "or run safe commands, then synthesize a clear, accurate final answer."
    )

    @classmethod
    def from_env(
        cls,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        workspace: str | Path | None = None,
        max_steps: int | None = None,
        temperature: float | None = None,
        timeout_seconds: float | None = None,
        dry_run: bool = False,
        allow_shell: bool = False,
    ) -> "AgentConfig":
        """Build configuration from explicit overrides and environment variables."""
        resolved_key = (
            api_key
            if api_key is not None
            else os.environ.get("XAI_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
        )
        resolved_base = (
            base_url
            if base_url is not None
            else os.environ.get("XAI_BASE_URL")
            or os.environ.get("OPENAI_BASE_URL")
            or DEFAULT_XAI_BASE_URL
        ).rstrip("/")
        resolved_model = (
            model
            if model is not None
            else os.environ.get("GROK_MODEL") or DEFAULT_GROK_MODEL
        )
        resolved_workspace = Path(workspace or ".").resolve()

        return cls(
            api_key=resolved_key,
            base_url=resolved_base,
            model=resolved_model,
            workspace=resolved_workspace,
            max_steps=max_steps if max_steps is not None else 8,
            temperature=temperature if temperature is not None else 0.2,
            timeout_seconds=timeout_seconds if timeout_seconds is not None else 45.0,
            dry_run=dry_run,
            allow_shell=allow_shell,
        )
