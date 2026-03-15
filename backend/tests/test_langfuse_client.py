"""Tests for LangfuseClient no-op behavior when not configured."""

from unittest.mock import patch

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
