"""Web fetching tool with HTML text extraction and dry-run support."""

from __future__ import annotations

import urllib.request
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse

from grok_pulse.tools.base import ToolContext, ToolSpec


class _TextExtractor(HTMLParser):
    """Minimal HTML-to-text extractor that skips script/style blocks."""

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"script", "style", "noscript"}:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"script", "style", "noscript"} and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            stripped = data.strip()
            if stripped:
                self._chunks.append(stripped)

    def get_text(self) -> str:
        return " ".join(self._chunks)


def _validate_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Invalid HTTP(S) URL: '{url}'")
    return url


def web_fetch_handler(args: dict[str, Any], ctx: ToolContext) -> str:
    """Fetch a public web page and return extracted text."""
    url = _validate_url(str(args["url"]))
    max_chars = int(args.get("max_chars", 6000))

    if ctx.dry_run:
        return (
            f"[dry-run] Mocked web_fetch for '{url}': "
            "Simulated public documentation and API reference summary."
        )

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "grok-pulse-agent/0.1 (+https://github.com)"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310
        raw = resp.read().decode("utf-8", errors="replace")
        content_type = resp.headers.get("Content-Type", "")

    if "html" in content_type.lower():
        parser = _TextExtractor()
        parser.feed(raw)
        text = parser.get_text()
    else:
        text = raw

    if len(text) > max_chars:
        return text[:max_chars] + f"\n... [truncated to {max_chars} chars]"
    return text


def get_web_tools() -> list[ToolSpec]:
    """Return all web tool specifications."""
    return [
        ToolSpec(
            name="web_fetch",
            description="Fetch a public HTTP/HTTPS URL and return clean text content.",
            parameters={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "Public http:// or https:// URL to fetch.",
                    },
                    "max_chars": {
                        "type": "integer",
                        "description": "Maximum characters to return (default 6000).",
                    },
                },
                "required": ["url"],
            },
            handler=web_fetch_handler,
        )
    ]
