"""Unit tests for GrokClient payload parsing and MockGrokClient."""

from __future__ import annotations

import json
from io import BytesIO
from unittest.mock import patch

import pytest

from grok_pulse.client import GrokClient, GrokClientError, MockGrokClient, _parse_chat_completion


def test_grok_client_requires_api_key() -> None:
    with pytest.raises(ValueError, match="Missing API key"):
        GrokClient(api_key="")


def test_parse_chat_completion_with_tool_calls() -> None:
    payload = {
        "choices": [
            {
                "message": {
                    "content": "Checking files.",
                    "tool_calls": [
                        {
                            "id": "call_abc",
                            "type": "function",
                            "function": {
                                "name": "read_file",
                                "arguments": '{"path": "README.md"}',
                            },
                        }
                    ],
                }
            }
        ],
        "usage": {"total_tokens": 95},
    }
    resp = _parse_chat_completion(payload)
    assert resp.content == "Checking files."
    assert resp.total_tokens == 95
    assert len(resp.tool_calls) == 1
    assert resp.tool_calls[0].id == "call_abc"
    assert resp.tool_calls[0].name == "read_file"
    assert resp.tool_calls[0].arguments == {"path": "README.md"}


def test_parse_chat_completion_missing_choices_raises() -> None:
    with pytest.raises(GrokClientError, match="missing 'choices'"):
        _parse_chat_completion({"id": "bad"})


def test_grok_client_posts_expected_request() -> None:
    fake_body = json.dumps(
        {
            "choices": [{"message": {"content": "Hello from Grok", "tool_calls": []}}],
            "usage": {"total_tokens": 42},
        }
    ).encode("utf-8")

    class _FakeResp(BytesIO):
        def __enter__(self) -> "_FakeResp":
            return self

        def __exit__(self, *args: object) -> None:
            self.close()

    captured: dict[str, object] = {}

    def _fake_urlopen(req, timeout=0):  # noqa: ANN001, ANN202
        captured["url"] = req.full_url
        captured["auth"] = req.get_header("Authorization")
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return _FakeResp(fake_body)

    client = GrokClient(api_key="xai-test-key", base_url="https://api.x.ai/v1")
    with patch("urllib.request.urlopen", side_effect=_fake_urlopen):
        resp = client.chat(
            messages=[{"role": "user", "content": "Hi"}],
            tools=[],
            model="grok-4",
            temperature=0.1,
        )

    assert resp.content == "Hello from Grok"
    assert resp.total_tokens == 42
    assert captured["url"] == "https://api.x.ai/v1/chat/completions"
    assert captured["auth"] == "Bearer xai-test-key"
    assert captured["body"]["model"] == "grok-4"


def test_mock_grok_client_two_turn_flow() -> None:
    mock = MockGrokClient()
    turn1 = mock.chat(
        messages=[{"role": "user", "content": "Inspect project"}],
        tools=[],
        model="grok-4",
        temperature=0.2,
    )
    assert len(turn1.tool_calls) == 2

    turn2 = mock.chat(
        messages=[
            {"role": "user", "content": "Inspect project"},
            {"role": "tool", "tool_call_id": "dry_call_1", "content": "[FILE] README.md"},
        ],
        tools=[],
        model="grok-4",
        temperature=0.2,
    )
    assert turn2.tool_calls == []
    assert "Dry-run research summary" in (turn2.content or "")
