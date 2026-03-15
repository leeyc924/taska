from unittest.mock import MagicMock, patch

import pytest

from app.services.langfuse_client import LangfuseClient


class TestFetchPrompt:
    def test_fetch_prompt_returns_none_when_disabled(self) -> None:
        client = LangfuseClient()
        result = client.fetch_prompt("my-prompt", label="prod")
        assert result is None

    def test_fetch_prompt_returns_text_when_configured(self) -> None:
        client = LangfuseClient()
        mock_langfuse = MagicMock()
        mock_prompt = MagicMock()
        mock_prompt.prompt = "You are a spec writer. Version 3."
        mock_prompt.version = 3
        mock_langfuse.get_prompt.return_value = mock_prompt
        client._client = mock_langfuse

        result = client.fetch_prompt("spec-writer", label="prod")

        assert result is not None
        assert result["text"] == "You are a spec writer. Version 3."
        assert result["version"] == 3
        mock_langfuse.get_prompt.assert_called_once_with("spec-writer", label="prod")

    def test_fetch_prompt_returns_none_on_error(self) -> None:
        client = LangfuseClient()
        mock_langfuse = MagicMock()
        mock_langfuse.get_prompt.side_effect = Exception("Not found")
        client._client = mock_langfuse

        result = client.fetch_prompt("nonexistent", label="prod")
        assert result is None

    def test_fetch_prompt_without_label(self) -> None:
        client = LangfuseClient()
        mock_langfuse = MagicMock()
        mock_prompt = MagicMock()
        mock_prompt.prompt = "Hello prompt"
        mock_prompt.version = 1
        mock_langfuse.get_prompt.return_value = mock_prompt
        client._client = mock_langfuse

        result = client.fetch_prompt("test-prompt")

        assert result is not None
        mock_langfuse.get_prompt.assert_called_once_with("test-prompt", label=None)
