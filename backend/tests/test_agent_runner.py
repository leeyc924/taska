import asyncio
from unittest.mock import AsyncMock

import pytest

from app.services.agent_runner import AgentRunner, AgentResult
from app.utils.claude_client import ClaudeResponse


def _make_mock_client(text: str = "Hello world", delay: float = 0.0):
    """Create a mock ClaudeClient returning a fixed response."""
    mock = AsyncMock()
    response = ClaudeResponse(
        text=text, input_tokens=10, output_tokens=20, model="test-model"
    )

    async def fake_send(**kwargs):
        if delay > 0:
            await asyncio.sleep(delay)
        return response

    mock.send_message = AsyncMock(side_effect=fake_send)
    return mock


class TestAgentRunnerRun:
    @pytest.mark.asyncio
    async def test_returns_agent_result(self):
        client = _make_mock_client("result text")
        runner = AgentRunner(claude_client=client)
        result = await runner.run(
            system_prompt="sys",
            user_message="msg",
            model="test-model",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
        )
        assert isinstance(result, AgentResult)
        assert result.output_text == "result text"
        assert result.input_tokens == 10
        assert result.output_tokens == 20
        assert result.model == "test-model"
        assert result.duration_ms >= 0

    @pytest.mark.asyncio
    async def test_summary_truncated_at_200(self):
        long_text = "a" * 300
        client = _make_mock_client(long_text)
        runner = AgentRunner(claude_client=client)
        result = await runner.run(
            system_prompt="sys",
            user_message="msg",
            model="m",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
        )
        assert len(result.summary) == 203  # 200 + "..."
        assert result.summary.endswith("...")

    @pytest.mark.asyncio
    async def test_summary_not_truncated_when_short(self):
        client = _make_mock_client("short")
        runner = AgentRunner(claude_client=client)
        result = await runner.run(
            system_prompt="sys",
            user_message="msg",
            model="m",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
        )
        assert result.summary == "short"

    @pytest.mark.asyncio
    async def test_timeout_raises(self):
        client = _make_mock_client("x", delay=2.0)
        runner = AgentRunner(claude_client=client)
        with pytest.raises(TimeoutError, match="timed out"):
            await runner.run(
                system_prompt="sys",
                user_message="msg",
                model="m",
                max_tokens=100,
                temperature=0.5,
                timeout_ms=50,  # 50ms timeout
                project_id="p",
                task_id="t",
                run_id="r",
                step_id="s",
            )

    @pytest.mark.asyncio
    async def test_on_log_called(self):
        client = _make_mock_client("text")
        runner = AgentRunner(claude_client=client)
        logs: list[str] = []

        async def capture_log(msg: str):
            logs.append(msg)

        await runner.run(
            system_prompt="sys",
            user_message="msg",
            model="my-model",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
            on_log=capture_log,
        )
        assert len(logs) == 2
        assert "started" in logs[0]
        assert "completed" in logs[1]

    @pytest.mark.asyncio
    async def test_artifacts_empty_by_default(self):
        client = _make_mock_client("x")
        runner = AgentRunner(claude_client=client)
        result = await runner.run(
            system_prompt="sys",
            user_message="msg",
            model="m",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
        )
        assert result.artifacts == []
