# Grok Pulse Agent

[![CI](https://github.com/your-org/grok-pulse-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/grok-pulse-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

**Grok Pulse Agent** is a lightweight, zero-dependency autonomous CLI research and task-runner built for **xAI's Grok API (`https://api.x.ai/v1`)** and any **OpenAI-compatible** chat-completions endpoint.

It implements a clean ReAct / tool-calling loop with sandboxed file tools, HTML-to-text web fetching, guarded shell execution, structured **JSON** and **Markdown** reporting, and an offline `--dry-run` mode for deterministic testing without an API key.

---

## Architecture

```text
+--------------------+      tools + messages      +--------------------------+
|   CLI (grok-pulse) | -------------------------> |       PulseRunner        |
|  run | tools |     |                            |  (max_steps, trace,      |
|  doctor            | <------------------------- |   token accounting)      |
+--------------------+       AgentReport          +--------------------------+
                                                     |                    |
                                                     v                    v
                                        +--------------------+  +------------------+
                                        |     GrokClient     |  |   ToolRegistry   |
                                        |  api.x.ai /v1      |  | - list_dir       |
                                        |  OpenAI-compatible |  | - read_file      |
                                        |  (or MockGrok)     |  | - write_file     |
                                        +--------------------+  | - web_fetch      |
                                                                | - run_shell      |
                                                                +------------------+
```

### Core Components

- **`grok_pulse.config` (`AgentConfig`)**: Reads `XAI_API_KEY` (with `OPENAI_API_KEY` fallback), `XAI_BASE_URL` (defaults to `https://api.x.ai/v1`), and `GROK_MODEL` (defaults to `grok-4`).
- **`grok_pulse.client` (`GrokClient`, `MockGrokClient`)**: Standard-library HTTP client for `/chat/completions` with OpenAI-compatible `tools` + `tool_choice="auto"`, plus a deterministic offline mock client for `--dry-run`.
- **`grok_pulse.tools` (`ToolRegistry`)**:
  - `list_dir`, `read_file`, `write_file`: Workspace-sandboxed (blocks directory traversal outside `--workspace`).
  - `web_fetch`: Validates `http://` / `https://` URLs and extracts clean text from HTML.
  - `run_shell`: Disabled by default; requires `--allow-shell` in live mode and blocks destructive patterns.
- **`grok_pulse.runner` (`PulseRunner`)**: Executes the multi-step reasoning and tool-calling loop, recording every `AgentStep` and tool timing.
- **`grok_pulse.output`**: Renders structured `json` or `markdown` reports to stdout or `--output <path>`.

---

## Quickstart

### 1. Install

```bash
git clone https://github.com/your-org/grok-pulse-agent.git
cd grok-pulse-agent
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
# .\.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
```

### 2. Run Offline Dry-Run (No API Key Required)

```bash
grok-pulse run "Inspect the workspace and summarize the project structure" --dry-run
```

Emit structured JSON and save it to a file:

```bash
grok-pulse run "Audit repository files" --dry-run --format json --output report.json
```

### 3. Run Live with xAI Grok API

```bash
export XAI_API_KEY="xai-your-key-here"
grok-pulse run "Read pyproject.toml and summarize dependencies and entrypoints" --model grok-4
```

### 4. Use Any OpenAI-Compatible Endpoint

```bash
export OPENAI_API_KEY="your-key"
export OPENAI_BASE_URL="https://api.openai.com/v1"
grok-pulse run "Inspect README.md and suggest improvements" --model gpt-4o-mini
```

---

## CLI Reference

| Command | Description |
| --- | --- |
| `grok-pulse run "<task>"` | Execute an autonomous multi-step task. |
| `grok-pulse tools [--format json\|text]` | Inspect registered OpenAI-compatible tool schemas. |
| `grok-pulse doctor` | Check environment variables, endpoint, and workspace readiness. |

### Key `run` Flags

- `--dry-run`: Use `MockGrokClient` and simulate `write_file`, `web_fetch`, and `run_shell` without side effects or network calls.
- `--format markdown|json`: Choose output format (default: `markdown`).
- `--output <path>`: Write the rendered report to a file.
- `--workspace <dir>`: Root directory for file and shell tools (default: `.`).
- `--max-steps <n>`: Maximum reasoning/tool iterations (default: `8`).
- `--allow-shell`: Enable live `run_shell` execution (off by default).

---

## Running Tests

```bash
pytest
```

All tests run completely offline with zero external API keys required.

---

## License

MIT License — see [LICENSE](LICENSE) for details.
