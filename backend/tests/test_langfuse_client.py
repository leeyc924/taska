"""Tests for LangfuseClient no-op behavior when not configured."""

from unittest.mock import patch, MagicMock

from app.services.langfuse_client import LangfuseClient


def test_langfuse_client_noop_when_not_configured():
    """LangfuseClient should gracefully no-op when keys are empty."""
    with patch("app.services.langfuse_client.settings") as mock_settings:
        mock_settings.langfuse_public_key = ""
        mock_settings.langfuse_secret_key = ""
        mock_settings.langfuse_host = "http://localhost:3000"

        client = LangfuseClient()

        assert not client.enabled
        assert client.create_trace("run-1", "Test Task") is None
        assert client.create_span("trace-1", "step-1", "agent-1") is None
        client.log_generation("t", None, "model", "in", "out", {})
        client.flush()


def test_langfuse_client_enabled_property():
    """enabled property should reflect whether client is initialized."""
    with patch("app.services.langfuse_client.settings") as mock_settings:
        mock_settings.langfuse_public_key = ""
        mock_settings.langfuse_secret_key = ""
        mock_settings.langfuse_host = ""

        client = LangfuseClient()
        assert not client.enabled


def test_langfuse_client_enabled_when_configured():
    """When keys are set, Langfuse client is initialized."""
    with patch("app.services.langfuse_client.settings") as mock_settings, \
         patch("app.services.langfuse_client.Langfuse") as mock_langfuse_cls:
        mock_settings.langfuse_public_key = "pk-test"
        mock_settings.langfuse_secret_key = "sk-test"
        mock_settings.langfuse_host = "http://localhost:3000"

        mock_instance = MagicMock()
        mock_langfuse_cls.return_value = mock_instance

        client = LangfuseClient()
        assert client.enabled


def test_langfuse_create_trace_when_configured():
    with patch("app.services.langfuse_client.settings") as mock_settings, \
         patch("app.services.langfuse_client.Langfuse") as mock_langfuse_cls:
        mock_settings.langfuse_public_key = "pk"
        mock_settings.langfuse_secret_key = "sk"
        mock_settings.langfuse_host = "http://localhost:3000"

        mock_instance = MagicMock()
        mock_trace = MagicMock()
        mock_trace.id = "trace-123"
        mock_instance.trace.return_value = mock_trace
        mock_langfuse_cls.return_value = mock_instance

        client = LangfuseClient()
        result = client.create_trace("run-1", "My Task")

        assert result == "trace-123"
        mock_instance.trace.assert_called_once_with(id="run-1", name="My Task")


def test_langfuse_create_span_when_configured():
    with patch("app.services.langfuse_client.settings") as mock_settings, \
         patch("app.services.langfuse_client.Langfuse") as mock_langfuse_cls:
        mock_settings.langfuse_public_key = "pk"
        mock_settings.langfuse_secret_key = "sk"
        mock_settings.langfuse_host = "http://localhost:3000"

        mock_instance = MagicMock()
        mock_span = MagicMock()
        mock_instance.span.return_value = mock_span
        mock_langfuse_cls.return_value = mock_instance

        client = LangfuseClient()
        result = client.create_span("trace-1", "step-0", "Agent-0")

        assert result == mock_span
        mock_instance.span.assert_called_once_with(
            trace_id="trace-1", name="step-0: Agent-0"
        )


def test_langfuse_log_generation_when_configured():
    with patch("app.services.langfuse_client.settings") as mock_settings, \
         patch("app.services.langfuse_client.Langfuse") as mock_langfuse_cls:
        mock_settings.langfuse_public_key = "pk"
        mock_settings.langfuse_secret_key = "sk"
        mock_settings.langfuse_host = "http://localhost:3000"

        mock_instance = MagicMock()
        mock_langfuse_cls.return_value = mock_instance

        client = LangfuseClient()
        client.log_generation(
            trace_id="t1",
            span_id="s1",
            model="claude-sonnet",
            input_text="input text",
            output_text="output text",
            usage={"input_tokens": 10},
        )

        mock_instance.generation.assert_called_once()


def test_langfuse_flush_when_configured():
    with patch("app.services.langfuse_client.settings") as mock_settings, \
         patch("app.services.langfuse_client.Langfuse") as mock_langfuse_cls:
        mock_settings.langfuse_public_key = "pk"
        mock_settings.langfuse_secret_key = "sk"
        mock_settings.langfuse_host = "http://localhost:3000"

        mock_instance = MagicMock()
        mock_langfuse_cls.return_value = mock_instance

        client = LangfuseClient()
        client.flush()

        mock_instance.flush.assert_called_once()
