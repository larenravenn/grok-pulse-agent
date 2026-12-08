"""Autonomous ReAct / tool-calling runner for Grok Pulse Agent."""

from __future__ import annotations

import json
from typing import Any

from grok_pulse.client import GrokClient, LLMClient, MockGrokClient
from grok_pulse.config import AgentConfig
from grok_pulse.models import AgentReport, AgentStep, ToolResult
from grok_pulse.tools import ToolContext, ToolRegistry, build_default_registry


class PulseRunner:
    """Executes an autonomous multi-step tool-calling loop against an LLM endpoint."""

    def __init__(
        self,
        config: AgentConfig,
        *,
        client: LLMClient | None = None,
        registry: ToolRegistry | None = None,
    ) -> None:
        self.config = config
        self.registry = registry or build_default_registry()
        if client is not None:
            self.client: LLMClient = client
        elif config.dry_run:
            self.client = MockGrokClient()
        else:
            self.client = GrokClient(
                api_key=config.api_key,
                base_url=config.base_url,
                timeout_seconds=config.timeout_seconds,
            )

    def run(self, task: str) -> AgentReport:
        """Run the autonomous agent loop until completion, max_steps, or error."""
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self.config.system_prompt},
            {"role": "user", "content": task},
        ]
        tools_schema = self.registry.to_openai_tools()
        ctx = ToolContext(
            workspace=self.config.workspace,
            dry_run=self.config.dry_run,
            allow_shell=self.config.allow_shell,
        )

        steps: list[AgentStep] = []
        total_tokens = 0

        for step_num in range(1, self.config.max_steps + 1):
            try:
                response = self.client.chat(
                    messages=messages,
                    tools=tools_schema,
                    model=self.config.model,
                    temperature=self.config.temperature,
                )
            except Exception as exc:  # noqa: BLE001
                return AgentReport(
                    task=task,
                    model=self.config.model,
                    base_url=self.config.base_url,
                    dry_run=self.config.dry_run,
                    status="error",
                    final_answer="",
                    steps=steps,
                    total_tokens=total_tokens,
                    error=str(exc),
                )

            total_tokens += response.total_tokens

            if not response.tool_calls:
                final_text = response.content or ""
                steps.append(
                    AgentStep(
                        step_number=step_num,
                        assistant_content=final_text,
                    )
                )
                return AgentReport(
                    task=task,
                    model=self.config.model,
                    base_url=self.config.base_url,
                    dry_run=self.config.dry_run,
                    status="completed",
                    final_answer=final_text,
                    steps=steps,
                    total_tokens=total_tokens,
                )

            assistant_msg: dict[str, Any] = {
                "role": "assistant",
                "content": response.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.name,
                            "arguments": json.dumps(tc.arguments),
                        },
                    }
                    for tc in response.tool_calls
                ],
            }
            messages.append(assistant_msg)

            results: list[ToolResult] = []
            for tc in response.tool_calls:
                res = self.registry.execute(tc, ctx)
                results.append(res)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": res.output,
                    }
                )

            steps.append(
                AgentStep(
                    step_number=step_num,
                    assistant_content=response.content,
                    tool_calls=response.tool_calls,
                    tool_results=results,
                )
            )

        return AgentReport(
            task=task,
            model=self.config.model,
            base_url=self.config.base_url,
            dry_run=self.config.dry_run,
            status="max_steps_reached",
            final_answer="Stopped after reaching max_steps without a final answer.",
            steps=steps,
            total_tokens=total_tokens,
        )
