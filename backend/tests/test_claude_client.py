"""Tests for ClaudeClient."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch, MagicMock

import pytest

from app.utils.claude_client import ClaudeClient, ClaudeResponse


@pytest.fixture(autouse=True)
def _mock_settings():
    """Ensure settings has valid auth for all tests."""
    with patch("app.utils.claude_client.settings") as mock_settings:
        mock_settings.anthropic_auth_token = ""
        mock_settings.anthropic_api_key = "test-api-key"
        yield mock_settings


def _make_text_block(text: str):
    return SimpleNamespace(type="text", text=text)


def _make_tool_block(tool_id: str, name: str, tool_input: dict):
    return SimpleNamespace(type="tool_use", id=tool_id, name=name, input=tool_input)


def _make_response(content_blocks, input_tokens=10, output_tokens=20):
    return SimpleNamespace(
        content=content_blocks,
        usage=SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens),
    )


class TestClaudeClientSendMessage:
    @pytest.mark.asyncio
    async def test_send_message_text_only(self):
        response = _make_response([_make_text_block("Hello")])

        with patch("app.utils.claude_client.AsyncAnthropic") as mock_cls:
            mock_instance = MagicMock()
            mock_instance.messages.create = AsyncMock(return_value=response)
            mock_cls.return_value = mock_instance

            client = ClaudeClient()
            result = await client.send_message(
                system_prompt="sys",
                user_message="hi",
            )

        assert isinstance(result, ClaudeResponse)
        assert result.text == "Hello"
        assert result.input_tokens == 10
        assert result.output_tokens == 20
        assert result.tool_calls is None
        assert result.messages is not None
        assert len(result.messages) == 2  # user + assistant

    @pytest.mark.asyncio
    async def test_send_message_with_tools(self):
        response = _make_response([
            _make_text_block(""),
            _make_tool_block("t1", "my_tool", {"key": "val"}),
        ])

        with patch("app.utils.claude_client.AsyncAnthropic") as mock_cls:
            mock_instance = MagicMock()
            mock_instance.messages.create = AsyncMock(return_value=response)
            mock_cls.return_value = mock_instance

            client = ClaudeClient()
            result = await client.send_message(
                system_prompt="sys",
                user_message="use tool",
                tools=[{"name": "my_tool", "description": "test", "input_schema": {}}],
            )

        assert result.tool_calls is not None
        assert len(result.tool_calls) == 1
        assert result.tool_calls[0]["name"] == "my_tool"
        assert result.tool_calls[0]["id"] == "t1"

    @pytest.mark.asyncio
    async def test_send_message_without_tools(self):
        response = _make_response([_make_text_block("ok")])

        with patch("app.utils.claude_client.AsyncAnthropic") as mock_cls:
            mock_instance = MagicMock()
            mock_instance.messages.create = AsyncMock(return_value=response)
            mock_cls.return_value = mock_instance

            client = ClaudeClient()
            result = await client.send_message(
                system_prompt="sys",
                user_message="hi",
                tools=None,
            )

        # No tools kwarg should be passed
        call_kwargs = mock_instance.messages.create.call_args.kwargs
        assert "tools" not in call_kwargs
        assert result.text == "ok"


class TestClaudeClientSendToolResults:
    @pytest.mark.asyncio
    async def test_send_tool_results(self):
        response = _make_response([_make_text_block("final answer")])

        with patch("app.utils.claude_client.AsyncAnthropic") as mock_cls:
            mock_instance = MagicMock()
            mock_instance.messages.create = AsyncMock(return_value=response)
            mock_cls.return_value = mock_instance

            client = ClaudeClient()
            result = await client.send_tool_results(
                system_prompt="sys",
                messages=[{"role": "user", "content": "use tool"}],
                tool_results=[{"tool_use_id": "t1", "content": "result"}],
                tools=[{"name": "my_tool", "description": "test", "input_schema": {}}],
            )

        assert result.text == "final answer"
        call_kwargs = mock_instance.messages.create.call_args.kwargs
        assert "tools" in call_kwargs

    @pytest.mark.asyncio
    async def test_send_tool_results_no_tools(self):
        response = _make_response([_make_text_block("done")])

        with patch("app.utils.claude_client.AsyncAnthropic") as mock_cls:
            mock_instance = MagicMock()
            mock_instance.messages.create = AsyncMock(return_value=response)
            mock_cls.return_value = mock_instance

            client = ClaudeClient()
            result = await client.send_tool_results(
                system_prompt="sys",
                messages=[{"role": "user", "content": "hi"}],
                tool_results=[{"tool_use_id": "t1", "content": "ok"}],
                tools=None,
            )

        assert result.text == "done"
        call_kwargs = mock_instance.messages.create.call_args.kwargs
        assert "tools" not in call_kwargs


class TestParseResponse:
    def test_mixed_text_and_tool(self):
        with patch("app.utils.claude_client.AsyncAnthropic"):
            client = ClaudeClient()

        response = _make_response([
            _make_text_block("some text"),
            _make_tool_block("t1", "tool_a", {"x": 1}),
        ])

        result = client._parse_response(
            response, "test-model", messages=[{"role": "user", "content": "hi"}]
        )

        assert result.text == "some text"
        assert result.tool_calls is not None
        assert len(result.tool_calls) == 1
        assert result.messages[-1]["role"] == "assistant"
        # assistant content should have both text and tool_use blocks
        assistant_content = result.messages[-1]["content"]
        assert len(assistant_content) == 2
        assert assistant_content[0]["type"] == "text"
        assert assistant_content[1]["type"] == "tool_use"

    def test_text_only_no_tool_calls(self):
        with patch("app.utils.claude_client.AsyncAnthropic"):
            client = ClaudeClient()

        response = _make_response([_make_text_block("just text")])

        result = client._parse_response(
            response, "test-model", messages=[]
        )

        assert result.text == "just text"
        assert result.tool_calls is None


class TestClaudeClientAuth:
    def test_prefers_auth_token_over_api_key(self, _mock_settings):
        _mock_settings.anthropic_auth_token = "sk-ant-oat01-token"
        _mock_settings.anthropic_api_key = "sk-ant-api03-key"
        with patch("app.utils.claude_client.AsyncAnthropic") as mock_cls:
            ClaudeClient()
            mock_cls.assert_called_once_with(auth_token="sk-ant-oat01-token")

    def test_falls_back_to_api_key(self, _mock_settings):
        _mock_settings.anthropic_auth_token = ""
        _mock_settings.anthropic_api_key = "sk-ant-api03-key"
        with patch("app.utils.claude_client.AsyncAnthropic") as mock_cls:
            ClaudeClient()
            mock_cls.assert_called_once_with(api_key="sk-ant-api03-key")

    def test_raises_when_no_auth(self, _mock_settings):
        _mock_settings.anthropic_auth_token = ""
        _mock_settings.anthropic_api_key = ""
        with patch("app.utils.claude_client.AsyncAnthropic"):
            with pytest.raises(ValueError, match="auth"):
                ClaudeClient()
