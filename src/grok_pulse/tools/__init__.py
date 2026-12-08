"""Built-in tool registry assembly."""

from __future__ import annotations

from grok_pulse.tools.base import ToolContext, ToolRegistry, ToolSpec
from grok_pulse.tools.file_tools import get_file_tools
from grok_pulse.tools.shell_tools import get_shell_tools
from grok_pulse.tools.web_tools import get_web_tools


def build_default_registry() -> ToolRegistry:
    """Create a ToolRegistry populated with built-in file, web, and shell tools."""
    registry = ToolRegistry()
    for spec in [*get_file_tools(), *get_web_tools(), *get_shell_tools()]:
        registry.register(spec)
    return registry


__all__ = ["ToolContext", "ToolRegistry", "ToolSpec", "build_default_registry"]
