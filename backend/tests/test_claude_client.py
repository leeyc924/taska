"""Tests for ClaudeClient (CLI-based)."""

import json
from unittest.mock import AsyncMock, patch, MagicMock

import pytest

from app.utils.claude_client import ClaudeClient, ClaudeResponse


def _make_cli_output(
    result: str = "Hello",
    input_tokens: int = 10,
    output_tokens: int = 20,
    model: str = "claude-sonnet-4-6",
) -> bytes:
    data = {
        "type": "result",
        "subtype": "success",
        "result": result,
        "usage": {"input_tokens": input_tokens, "output_tokens": output_tokens},
        "modelUsage": {model: {"inputTokens": input_tokens, "outputTokens": output_tokens}},
    }
    return json.dumps(data).encode()


@pytest.fixture
def mock_which():
    with patch("app.utils.claude_client.shutil.which", return_value="/usr/bin/claude"):
        yield


class TestClaudeClientInit:
    def test_raises_when_claude_not_found(self):
        with patch("app.utils.claude_client.shutil.which", return_value=None):
            with pytest.raises(ValueError, match="claude CLI not found"):
                ClaudeClient()

    def test_finds_claude_in_path(self, mock_which):
        client = ClaudeClient()
        assert client._claude_path == "/usr/bin/claude"


class TestClaudeClientSendMessage:
    @pytest.mark.asyncio
    async def test_send_message_returns_response(self, mock_which):
        mock_proc = AsyncMock()
        mock_proc.communicate = AsyncMock(return_value=(_make_cli_output("Hello world"), b""))
        mock_proc.returncode = 0

        with patch("app.utils.claude_client.asyncio.create_subprocess_exec", return_value=mock_proc):
            client = ClaudeClient()
            result = await client.send_message(
                system_prompt="sys",
                user_message="hi",
            )

        assert isinstance(result, ClaudeResponse)
        assert result.text == "Hello world"
        assert result.input_tokens == 10
        assert result.output_tokens == 20

    @pytest.mark.asyncio
    async def test_send_message_passes_correct_args(self, mock_which):
        mock_proc = AsyncMock()
        mock_proc.communicate = AsyncMock(return_value=(_make_cli_output(), b""))
        mock_proc.returncode = 0

        with patch("app.utils.claude_client.asyncio.create_subprocess_exec", return_value=mock_proc) as mock_exec:
            client = ClaudeClient()
            await client.send_message(
                system_prompt="system prompt",
                user_message="user msg",
                model="claude-haiku-4-5",
                max_tokens=100,
            )

        call_args = mock_exec.call_args[0]
        assert "/usr/bin/claude" in call_args
        assert "-p" in call_args
        assert "--model" in call_args
        idx = list(call_args).index("--model")
        assert call_args[idx + 1] == "claude-haiku-4-5"
        assert "--output-format" in call_args

    @pytest.mark.asyncio
    async def test_send_message_cli_failure(self, mock_which):
        mock_proc = AsyncMock()
        mock_proc.communicate = AsyncMock(return_value=(b"", b"some error"))
        mock_proc.returncode = 1

        with patch("app.utils.claude_client.asyncio.create_subprocess_exec", return_value=mock_proc):
            client = ClaudeClient()
            with pytest.raises(RuntimeError, match="claude CLI error"):
                await client.send_message(system_prompt="sys", user_message="hi")

    @pytest.mark.asyncio
    async def test_send_message_cli_failure_empty_stderr(self, mock_which):
        mock_proc = AsyncMock()
        mock_proc.communicate = AsyncMock(return_value=(b"", b""))
        mock_proc.returncode = 1

        with patch("app.utils.claude_client.asyncio.create_subprocess_exec", return_value=mock_proc):
            client = ClaudeClient()
            with pytest.raises(RuntimeError, match="claude CLI failed"):
                await client.send_message(system_prompt="sys", user_message="hi")

    @pytest.mark.asyncio
    async def test_send_message_with_tools_param(self, mock_which):
        """tools parameter is accepted but doesn't change CLI behavior."""
        mock_proc = AsyncMock()
        mock_proc.communicate = AsyncMock(return_value=(_make_cli_output(), b""))
        mock_proc.returncode = 0

        with patch("app.utils.claude_client.asyncio.create_subprocess_exec", return_value=mock_proc):
            client = ClaudeClient()
            result = await client.send_message(
                system_prompt="sys",
                user_message="hi",
                tools=[{"name": "test"}],
            )

        assert result.text == "Hello"


class TestClaudeClientSendToolResults:
    @pytest.mark.asyncio
    async def test_send_tool_results_combines_context(self, mock_which):
        mock_proc = AsyncMock()
        mock_proc.communicate = AsyncMock(return_value=(_make_cli_output("final answer"), b""))
        mock_proc.returncode = 0

        with patch("app.utils.claude_client.asyncio.create_subprocess_exec", return_value=mock_proc) as mock_exec:
            client = ClaudeClient()
            result = await client.send_tool_results(
                system_prompt="sys prompt",
                messages=[
                    {"role": "user", "content": "use tool"},
                    {"role": "assistant", "content": [{"type": "text", "text": "calling tool"}]},
                ],
                tool_results=[{"tool_use_id": "t1", "content": "result data"}],
            )

        assert result.text == "final answer"
        # Verify the prompt includes tool results
        call_args = mock_exec.call_args[0]
        prompt_idx = list(call_args).index("-p") + 1
        prompt = call_args[prompt_idx]
        assert "result data" in prompt
        assert "use tool" in prompt

    @pytest.mark.asyncio
    async def test_send_tool_results_with_string_content(self, mock_which):
        mock_proc = AsyncMock()
        mock_proc.communicate = AsyncMock(return_value=(_make_cli_output("ok"), b""))
        mock_proc.returncode = 0

        with patch("app.utils.claude_client.asyncio.create_subprocess_exec", return_value=mock_proc):
            client = ClaudeClient()
            result = await client.send_tool_results(
                system_prompt="sys",
                messages=[{"role": "user", "content": "simple string"}],
                tool_results=[{"tool_use_id": "t1", "content": "done"}],
            )

        assert result.text == "ok"


class TestParseCliResponse:
    def test_parses_full_response(self, mock_which):
        client = ClaudeClient()
        data = {
            "result": "output text",
            "usage": {"input_tokens": 15, "output_tokens": 25},
            "modelUsage": {"claude-opus-4-6": {"inputTokens": 15}},
        }
        result = client._parse_cli_response(data, "claude-sonnet-4-6")

        assert result.text == "output text"
        assert result.input_tokens == 15
        assert result.output_tokens == 25
        assert result.model == "claude-opus-4-6"

    def test_parses_minimal_response(self, mock_which):
        client = ClaudeClient()
        data = {"result": "hi"}
        result = client._parse_cli_response(data, "test-model")

        assert result.text == "hi"
        assert result.input_tokens == 0
        assert result.output_tokens == 0
        assert result.model == "test-model"

    def test_messages_structure(self, mock_which):
        client = ClaudeClient()
        data = {"result": "response text", "usage": {}, "modelUsage": {}}
        result = client._parse_cli_response(data, "m")

        assert result.messages is not None
        assert len(result.messages) == 2
        assert result.messages[0]["role"] == "user"
        assert result.messages[1]["role"] == "assistant"
